from django.db import transaction
from django.db.models import Q
from django.core.paginator import Paginator, PageNotAnInteger, EmptyPage
import logging

from .models import Product, Category, Cart, CartItem, Order, OrderItem

class ProductService:
    """商品服务类，处理商品相关的业务逻辑"""
    
    @staticmethod
    def get_featured_products(limit=6):
        """获取推荐商品"""
        return Product.objects.filter(is_active=True).order_by('-sales_count')[:limit]
    
    @staticmethod
    def search_products(query, page=1, per_page=12):
        """搜索商品"""
        if not query:
            return [], 0
            
        products = Product.objects.filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query)
        ).filter(is_active=True)
        
        return ProductService.paginate_products(products, page, per_page)
    
    @staticmethod
    def filter_products(category_id=None, sort_by=None, page=1, per_page=12):
        """筛选和排序商品"""
        products = Product.objects.filter(is_active=True)
        
        # 分类筛选
        if category_id:
            products = products.filter(category_id=category_id)
        
        # 排序
        if sort_by == 'price_asc':
            products = products.order_by('price')
        elif sort_by == 'price_desc':
            products = products.order_by('-price')
        elif sort_by == 'name_asc':
            products = products.order_by('name')
        elif sort_by == 'name_desc':
            products = products.order_by('-name')
        elif sort_by == 'newest':
            products = products.order_by('-created_at')
        else:
            products = products.order_by('-created_at')
            
        return ProductService.paginate_products(products, page, per_page)
    
    @staticmethod
    def paginate_products(products, page=1, per_page=12):
        """分页处理"""
        paginator = Paginator(products, per_page)
        try:
            paginated_products = paginator.page(page)
        except PageNotAnInteger:
            paginated_products = paginator.page(1)
        except EmptyPage:
            paginated_products = paginator.page(paginator.num_pages)
            
        return paginated_products, paginator.count
    
    @staticmethod
    def get_related_products(product, limit=4):
        """获取相关商品"""
        return Product.objects.filter(
            category=product.category,
            is_active=True
        ).exclude(pk=product.pk)[:limit]


class CartService:
    """购物车服务类，处理购物车相关的业务逻辑"""
    
    @staticmethod
    def add_to_cart(user, product_id, quantity=1):
        """添加商品到购物车"""
        logger = logging.getLogger(__name__)
        
        try:
            # 确保商品存在
            try:
                product = Product.objects.get(id=product_id)
            except Product.DoesNotExist:
                logger.error(f"Product with ID {product_id} does not exist")
                raise ValueError(f"商品不存在: ID {product_id}")
                
            # 确保数量合法
            if quantity <= 0:
                logger.warning(f"Invalid quantity {quantity}, setting to 1")
                quantity = 1
                
            # 获取或创建购物车
            cart, cart_created = Cart.objects.get_or_create(user=user)
            if cart_created:
                logger.info(f"Created new cart for user {user.username}")
                
            # 限制数量不超过库存
            if quantity > product.stock:
                logger.warning(f"Quantity {quantity} exceeds stock {product.stock}, limiting")
                quantity = product.stock
                
            # 如果商品已在购物车中，增加数量
            try:
                cart_item = CartItem.objects.get(cart=cart, product=product)
                cart_item.quantity += quantity
                if cart_item.quantity > product.stock:
                    cart_item.quantity = product.stock
                cart_item.save()
                logger.info(f"Product already in cart, updated quantity to {cart_item.quantity}")
            except CartItem.DoesNotExist:
                # 创建新的购物车项目
                cart_item = CartItem.objects.create(cart=cart, product=product, quantity=quantity)
                logger.info(f"Added new product to cart with quantity {quantity}")
            
            # 重新获取购物车以确保数据最新
            cart = Cart.objects.get(id=cart.id)
            
            # 手动计算购物车项目总数和总价，确保返回正确的值
            cart_items = CartItem.objects.filter(cart=cart)
            total_items = sum(item.quantity for item in cart_items)
            total_price = sum(item.product.price * item.quantity for item in cart_items)
            
            logger.info(f"Product {product_id} added to cart for user {user.username}, quantity: {quantity}, total items: {total_items}")
            return cart, cart_item
        except Exception as e:
            logger.error(f"Error adding product to cart: {str(e)}", exc_info=True)
            raise
    
    @staticmethod
    def update_cart_item(user, item_id, quantity):
        """更新购物车项目数量"""
        cart_item = CartItem.objects.get(id=item_id, cart__user=user)
        
        if quantity <= 0:
            cart_item.delete()
            return None
            
        if quantity > cart_item.product.stock:
            quantity = cart_item.product.stock
            
        cart_item.quantity = quantity
        cart_item.save()
        return cart_item
    
    @staticmethod
    def remove_from_cart(user, item_id):
        """从购物车中移除商品"""
        cart_item = CartItem.objects.get(id=item_id, cart__user=user)
        cart_item.delete()
        return cart_item.cart


class OrderService:
    """订单服务类，处理订单相关的业务逻辑"""
    
    @staticmethod
    def create_order(user, shipping_address, contact_phone, notes=""):
        """创建订单"""
        cart = Cart.objects.get(user=user)
        
        if not cart.items.exists():
            raise ValueError("购物车是空的")
            
        with transaction.atomic():
            # 创建订单
            order = Order.objects.create(
                user=user,
                shipping_address=shipping_address,
                contact_phone=contact_phone,
                notes=notes,
                total_amount=cart.total_price
            )
            
            # 创建订单项目
            for cart_item in cart.items.all():
                OrderItem.objects.create(
                    order=order,
                    product=cart_item.product,
                    quantity=cart_item.quantity,
                    price=cart_item.product.price
                )
                
                # 更新商品库存
                product = cart_item.product
                product.stock -= cart_item.quantity
                product.sales_count += cart_item.quantity
                product.save()
            
            # 清空购物车
            cart.items.all().delete()
            
        return order
    
    @staticmethod
    def cancel_order(user, order_id):
        """取消订单"""
        order = Order.objects.get(id=order_id, user=user)
        
        if order.status != 'pending':
            raise ValueError("只能取消待处理的订单")
            
        with transaction.atomic():
            # 恢复商品库存
            for item in order.items.all():
                product = item.product
                product.stock += item.quantity
                product.sales_count -= item.quantity
                product.save()
            
            # 更新订单状态
            order.status = 'cancelled'
            order.save()
            
        return order 