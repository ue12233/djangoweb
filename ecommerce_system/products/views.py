from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q
from .models import Product, Category, ProductReview, Cart, CartItem, Order, OrderItem, ReviewImage
from .forms import ProductForm, CategoryForm, ProductReviewForm, ProductSearchForm, CartItemForm, OrderForm, ReviewImageFormSet
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger
from django.db import transaction
from django.http import JsonResponse
import json
import logging
from .services import ProductService, CartService, OrderService
from collections import Counter

def is_staff_user(user):
    """检查用户是否为管理员"""
    return user.is_staff

def home(request):
    """首页视图"""
    # 使用推荐系统获取推荐商品，而不是使用ProductService
    # 但我们仍然保留分类数据
    categories = Category.objects.all()
    context = {
        'categories': categories,
        'use_smart_recommendations': True  # 标记使用智能推荐
    }
    return render(request, 'products/home.html', context)

def product_list(request):
    """商品列表视图"""
    # 获取筛选和排序参数
    category_id = request.GET.get('category')
    sort_by = request.GET.get('sort')
    page = request.GET.get('page', 1)
    
    # 使用服务层筛选和排序商品
    products, total_count = ProductService.filter_products(
        category_id=category_id,
        sort_by=sort_by,
        page=page
    )
    
    categories = Category.objects.all()
    context = {
        'products': products,
        'categories': categories,
        'current_category': category_id,
        'current_sort': sort_by
    }
    return render(request, 'products/product_list.html', context)

@login_required
def product_detail(request, pk):
    product = get_object_or_404(Product, id=pk)
    user_review = None
    if request.user.is_authenticated:
        user_review = ProductReview.objects.filter(product=product, user=request.user).first()
    
    # 获取最新评价
    latest_reviews = product.reviews.all().order_by('-created_at')[:3]
    
    # 统计每个星级的评价数量
    rating_counts = {}
    total_reviews = product.reviews.count()
    for i in range(1, 6):
        count = product.reviews.filter(rating=i).count()
        rating_counts[str(i)] = count
    
    reviews = product.reviews.all()
    rating_counter = Counter([review.rating for review in reviews])
    
    context = {
        'product': product,
        'user_review': user_review,
        'latest_reviews': latest_reviews,
        'rating_counts': rating_counts,
        'total_reviews': total_reviews,
        'rating_counter': rating_counter,
        'reviews_count': reviews.count(),
    }
    return render(request, 'products/product_detail.html', context)

def category_products(request, pk):
    """分类商品视图"""
    category = get_object_or_404(Category, pk=pk)
    page = request.GET.get('page', 1)
    
    # 使用服务层获取分类商品
    products, total_count = ProductService.filter_products(
        category_id=category.id,
        page=page
    )
    
    context = {
        'category': category,
        'products': products,
    }
    return render(request, 'products/category_products.html', context)

@login_required
def product_create(request):
    """创建商品"""
    if not request.user.is_staff:
        messages.error(request, '您没有权限添加产品')
        return redirect('products:product_list')
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            product.created_by = request.user
            product.save()
            messages.success(request, '产品添加成功')
            return redirect('products:product_detail', pk=product.pk)
    else:
        form = ProductForm()
    
    context = {
        'form': form,
        'categories': Category.objects.all().order_by('name'),
    }
    return render(request, 'products/product_form.html', context)

@login_required
def product_update(request, pk):
    """更新商品"""
    if not request.user.is_staff:
        messages.error(request, '您没有权限编辑产品')
        return redirect('products:product_list')
    
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, '产品更新成功')
            return redirect('products:product_detail', pk=product.pk)
    else:
        form = ProductForm(instance=product)
    
    context = {
        'form': form,
        'categories': Category.objects.all().order_by('name'),
    }
    return render(request, 'products/product_form.html', context)

@login_required
def product_delete(request, pk):
    """删除商品"""
    if not request.user.is_staff:
        messages.error(request, '您没有权限删除产品')
        return redirect('products:product_list')
    
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        messages.success(request, '产品删除成功')
        return redirect('products:product_list')
    
    return render(request, 'products/product_confirm_delete.html', {'product': product})

@login_required
def manage_categories(request):
    """管理分类"""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to manage categories.')
        return redirect('home')
        
    categories = Category.objects.all()
    
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, '分类已添加！')
            return redirect('products:manage_categories')
    else:
        form = CategoryForm()
    
    return render(request, 'products/manage_categories.html', {
        'categories': categories,
        'form': form
    })

@login_required
def edit_category(request, pk):
    """编辑分类"""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to edit categories.')
        return redirect('home')
        
    category = get_object_or_404(Category, pk=pk)
    
    if request.method == 'POST':
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, f'分类 {category.name} 已更新！')
            return redirect('products:manage_categories')
    else:
        form = CategoryForm(instance=category)
    
    return render(request, 'products/category_form.html', {
        'form': form,
        'category': category
    })

@login_required
def delete_category(request, pk):
    """删除分类"""
    if not request.user.is_staff:
        messages.error(request, 'You do not have permission to delete categories.')
        return redirect('home')
        
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        messages.success(request, '分类已删除！')
        return redirect('products:manage_categories')
    
    return render(request, 'products/category_confirm_delete.html', {'category': category})

@login_required
def cart_view(request):
    """购物车视图"""
    logger = logging.getLogger(__name__)
    logger.info(f"购物车视图请求: 用户={request.user.username}")
    
    try:
        # 获取或创建购物车
        cart, created = Cart.objects.get_or_create(user=request.user)
        if created:
            logger.info(f"为用户 {request.user.username} 创建了新的购物车")
        else:
            logger.info(f"找到用户 {request.user.username} 的购物车 (ID: {cart.id})")
        
        # 获取购物车项目
        cart_items = CartItem.objects.filter(cart=cart).select_related('product')
        logger.info(f"购物车项目数量: {cart_items.count()}")
        
        # 记录每个购物车项目的详细信息
        for item in cart_items:
            logger.info(f"购物车项目: ID={item.id}, 商品={item.product.name}, 数量={item.quantity}, 小计={item.total_price}")
        
        # 计算总价
        total = cart.total_price
        logger.info(f"购物车总价: {total}")
        
        context = {
            'cart': cart,
            'cart_items': cart_items,
            'total': total
        }
        
        return render(request, 'products/cart.html', context)
    except Exception as e:
        logger.error(f"购物车视图出错: {str(e)}", exc_info=True)
        messages.error(request, f"获取购物车时出错: {str(e)}")
        return redirect('products:product_list')

@login_required
def add_to_cart(request, product_id):
    """添加商品到购物车"""
    logger = logging.getLogger(__name__)
    logger.info(f"Add to cart request for product_id: {product_id}, user: {request.user.username}, method: {request.method}")
    logger.info(f"Request headers: {request.headers}")
    
    try:
        product = get_object_or_404(Product, id=product_id)
        logger.info(f"Found product: {product.name}, price: {product.price}, stock: {product.stock}")
        
        if request.method == 'POST':
            try:
                quantity = int(request.POST.get('quantity', 1))
                logger.info(f"Requested quantity: {quantity}")
            except ValueError:
                quantity = 1
                logger.warning(f"无效的数量值，默认为1，商品ID: {product_id}")
            
            # 使用服务层添加商品到购物车
            cart, cart_item = CartService.add_to_cart(request.user, product_id, quantity)
            logger.info(f"Cart after add: total_items={cart.total_items}, total_price={cart.total_price}")
            
            # 检查是否是AJAX请求
            is_ajax = request.headers.get('X-Requested-With') == 'XMLHttpRequest'
            logger.info(f"Is AJAX request: {is_ajax}")
            
            if is_ajax:
                # 计算实际的购物车项目总数
                cart_items = CartItem.objects.filter(cart=cart)
                total_items = sum(item.quantity for item in cart_items)
                total_price = sum(item.product.price * item.quantity for item in cart_items)
                
                response_data = {
                    'success': True,
                    'message': f'已将 {product.name} 添加到购物车',
                    'total_items': total_items,
                    'total': float(total_price)
                }
                logger.info(f"AJAX response: {response_data}")
                return JsonResponse(response_data)
            
            messages.success(request, f'已将 {product.name} 添加到购物车')
            return redirect('products:cart_view')
        
        # 对于GET请求，如果是AJAX请求，返回JSON响应
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            logger.warning(f"AJAX GET request received for add_to_cart, product_id: {product_id}")
            return JsonResponse({
                'success': False,
                'message': '请使用POST请求添加商品到购物车'
            }, status=400)
        
        return render(request, 'products/add_to_cart.html', {
            'product': product,
            'form': CartItemForm(initial={'quantity': 1})
        })
    except Exception as e:
        logger.error(f"添加商品到购物车时出错: {str(e)}", exc_info=True)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': f'发生错误: {str(e)}'
            }, status=500)
        messages.error(request, f'发生错误: {str(e)}')
        return redirect('products:product_list')

@login_required
def update_cart_item(request, item_id):
    """更新购物车项目"""
    cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    
    if request.method == 'POST':
        try:
            quantity = int(request.POST.get('quantity', 1))
            
            # 使用服务层更新购物车项目
            cart_item = CartService.update_cart_item(request.user, item_id, quantity)
            
            # 检查是否是AJAX请求
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                if cart_item:
                    return JsonResponse({
                        'success': True,
                        'message': '购物车已更新',
                        'quantity': cart_item.quantity,
                        'subtotal': float(cart_item.total_price),
                        'total': float(cart_item.cart.total_price),
                        'total_items': cart_item.cart.total_items
                    })
                else:
                    # 如果商品被移除（数量为0）
                    cart = Cart.objects.get(user=request.user)
                    return JsonResponse({
                        'success': True,
                        'message': '商品已从购物车中移除',
                        'removed': True,
                        'total': float(cart.total_price),
                        'total_items': cart.total_items
                    })
            
            messages.success(request, '购物车已更新')
        except (ValueError, TypeError):
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': '无效的数量'
                }, status=400)
            messages.error(request, '无效的数量')
    
    return redirect('products:cart_view')

@login_required
def remove_from_cart(request, item_id):
    """从购物车中移除商品"""
    logger = logging.getLogger(__name__)
    logger.info(f"Remove from cart request for item_id: {item_id}, user: {request.user.username}, method: {request.method}")
    
    try:
        cart_item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
        cart = cart_item.cart
        product_name = cart_item.product.name
        cart_item.delete()
        logger.info(f"Item {item_id} ({product_name}) removed from cart for user {request.user.username}")
        
        # 检查是否是AJAX请求
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            logger.info(f"AJAX response for remove_from_cart: success=True, total_items={cart.total_items}")
            return JsonResponse({
                'success': True,
                'message': '商品已从购物车中移除',
                'total': float(cart.total_price),
                'total_items': cart.total_items
            })
        
        messages.success(request, '商品已从购物车中移除')
        return redirect('products:cart_view')
    except Exception as e:
        logger.error(f"Error removing item from cart: {str(e)}", exc_info=True)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': f'发生错误: {str(e)}'
            }, status=500)
        messages.error(request, f'发生错误: {str(e)}')
        return redirect('products:cart_view')

@login_required
def checkout(request):
    """结账视图"""
    cart = get_object_or_404(Cart, user=request.user)
    
    if not cart.items.exists():
        messages.warning(request, '购物车为空，请先添加商品')
        return redirect('products:cart_view')
    
    if request.method == 'POST':
        # 处理下单逻辑
        form = OrderForm(request.POST, user=request.user)
        if form.is_valid():
            # 创建订单
            order = form.save(commit=False)
            order.user = request.user
            order.status = 'pending'  # 设置为待付款状态
            # 添加订单总金额
            order.total_amount = cart.total_price
            order.save()
            
            # 将购物车中的商品添加到订单中
            cart_items = CartItem.objects.filter(cart=cart)
            for item in cart_items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=item.product.price
                )
                # 更新商品库存
                product = item.product
                product.stock -= item.quantity
                product.sales_count += item.quantity
                product.save()
            
            # 清空购物车
            cart_items.delete()
            
            messages.success(request, '订单创建成功！')
            return redirect('products:order_detail', order_id=order.id)
    else:
        form = OrderForm(user=request.user)
    
    return render(request, 'products/checkout.html', {
        'cart': cart,
        'form': form
    })

@login_required
def order_list(request):
    """订单列表视图"""
    orders = Order.objects.filter(user=request.user)
    return render(request, 'products/order_list.html', {'orders': orders})

@login_required
def order_detail(request, order_id):
    """订单详情视图"""
    order = get_object_or_404(Order, id=order_id, user=request.user)
    order_items = order.items.all()
    
    # 检查是否已有支付记录
    from payments.models import Payment
    try:
        payment = Payment.objects.filter(order_id=str(order.id)).latest('created_at')
        payment_status = payment.get_status_display()
    except Payment.DoesNotExist:
        payment = None
        payment_status = None
    
    context = {
        'order': order,
        'order_items': order_items,
        'payment': payment,
        'payment_status': payment_status
    }
    
    return render(request, 'products/order_detail.html', context)

@login_required
def cancel_order(request, order_id):
    """取消订单"""
    try:
        # 使用服务层取消订单
        OrderService.cancel_order(request.user, order_id)
        return JsonResponse({'success': True})
    except ValueError as e:
        return JsonResponse({
            'success': False,
            'message': str(e)
        })
    except Exception as e:
        return JsonResponse({
            'success': False,
            'message': f'取消订单时出错: {str(e)}'
        })

@login_required
def user_orders(request):
    """用户订单列表"""
    orders = Order.objects.filter(user=request.user).order_by('-created_at')
    
    context = {
        'orders': orders
    }
    
    return render(request, 'products/user_orders.html', context)

@login_required
@user_passes_test(is_staff_user)
def admin_order_list(request):
    """管理员查看所有订单"""
    # 获取筛选参数
    status_filter = request.GET.get('status', '')
    search_query = request.GET.get('search', '')
    page = request.GET.get('page', 1)
    
    # 获取所有订单
    orders = Order.objects.all().order_by('-created_at')
    
    # 筛选功能
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    # 搜索功能
    if search_query:
        orders = orders.filter(
            Q(order_number__icontains=search_query) | 
            Q(user__username__icontains=search_query) |
            Q(user__email__icontains=search_query)
        )
    
    # 分页
    paginator = Paginator(orders, 20)  # 每页显示20个订单
    try:
        orders = paginator.page(page)
    except:
        orders = paginator.page(1)
    
    context = {
        'orders': orders,
        'status_choices': Order.STATUS_CHOICES,
        'current_status': status_filter,
        'search_query': search_query
    }
    
    return render(request, 'products/admin_order_list.html', context)

@login_required
@user_passes_test(is_staff_user)
def admin_order_detail(request, order_id):
    """管理员查看订单详情"""
    order = get_object_or_404(Order, id=order_id)
    
    # 如果是POST请求，处理状态更新
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status and new_status in dict(Order.STATUS_CHOICES):
            order.status = new_status
            order.save()
            messages.success(request, f'订单状态已更新为"{dict(Order.STATUS_CHOICES)[new_status]}"')
            return redirect('products:admin_order_detail', order_id=order.id)
    
    context = {
        'order': order,
        'status_choices': Order.STATUS_CHOICES
    }
    
    return render(request, 'products/admin_order_detail.html', context)

@login_required
@user_passes_test(is_staff_user)
def admin_delete_order(request, order_id):
    """管理员删除订单"""
    order = get_object_or_404(Order, id=order_id)
    
    if request.method == 'POST':
        try:
            # 如果订单不是已取消状态，需要恢复商品库存
            if order.status != 'cancelled':
                for item in order.items.all():
                    product = item.product
                    product.stock += item.quantity
                    product.sales_count -= item.quantity
                    product.save()
            
            # 删除订单
            order.delete()
            messages.success(request, '订单已成功删除')
            return redirect('products:admin_order_list')
        except Exception as e:
            messages.error(request, f'删除订单时出错: {str(e)}')
            return redirect('products:admin_order_detail', order_id=order.id)
    
    # GET请求显示确认页面
    context = {
        'order': order
    }
    
    return render(request, 'products/admin_order_confirm_delete.html', context)

def search_products(request):
    """商品搜索视图"""
    query = request.GET.get('q', '')
    page = request.GET.get('page', 1)
    
    # 使用服务层搜索商品
    products, total_count = ProductService.search_products(query, page)
    
    context = {
        'products': products,
        'query': query,
        'count': total_count
    }
    return render(request, 'products/search_results.html', context)

@login_required
def add_review(request, product_id):
    """添加商品评价"""
    logger = logging.getLogger(__name__)
    product = get_object_or_404(Product, id=product_id)
    
    # 检查用户是否已经评价过此商品
    if ProductReview.objects.filter(product=product, user=request.user).exists():
        messages.warning(request, "您已经评价过此商品")
        return redirect('products:product_detail', pk=product.id)
    
    if request.method == 'POST':
        form = ProductReviewForm(request.POST)
        formset = ReviewImageFormSet(request.POST, request.FILES)
        
        logger.debug(f"表单数据: {request.POST}")
        logger.debug(f"表单文件: {request.FILES}")
        
        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    review = form.save(commit=False)
                    review.product = product
                    review.user = request.user
                    # 确保评分是整数
                    review.rating = int(form.cleaned_data['rating'])
                    review.save()
                    
                    logger.info(f"用户 {request.user.username} 成功添加了对商品 {product.name} 的评价")
                    
                    # 保存评价图片
                    instances = formset.save(commit=False)
                    for instance in instances:
                        instance.review = review
                        instance.save()
                        logger.debug(f"保存了评价图片: {instance.image}")
                
                messages.success(request, "评价已成功提交")
                return redirect('products:product_detail', pk=product.id)
            except Exception as e:
                logger.error(f"保存评价时出错: {str(e)}", exc_info=True)
                messages.error(request, f"保存评价时出错: {str(e)}")
        else:
            logger.warning(f"表单验证失败: {form.errors}")
            logger.warning(f"图片表单验证失败: {formset.errors}")
    else:
        form = ProductReviewForm()
        formset = ReviewImageFormSet()
    
    return render(request, 'products/add_review.html', {
        'form': form,
        'formset': formset,
        'product': product
    })

@login_required
def edit_review(request, review_id):
    """编辑商品评价"""
    logger = logging.getLogger(__name__)
    review = get_object_or_404(ProductReview, id=review_id, user=request.user)
    
    if request.method == 'POST':
        form = ProductReviewForm(request.POST, instance=review)
        formset = ReviewImageFormSet(request.POST, request.FILES, instance=review)
        
        logger.debug(f"编辑评价表单数据: {request.POST}")
        logger.debug(f"编辑评价表单文件: {request.FILES}")
        
        if form.is_valid() and formset.is_valid():
            try:
                with transaction.atomic():
                    review = form.save(commit=False)
                    # 确保评分是整数
                    review.rating = int(form.cleaned_data['rating'])
                    review.save()
                    
                    # 保存评价图片
                    formset.save()
                    logger.info(f"用户 {request.user.username} 成功编辑了对商品 {review.product.name} 的评价")
                
                messages.success(request, "评价已成功更新")
                return redirect('products:product_detail', pk=review.product.id)
            except Exception as e:
                logger.error(f"更新评价时出错: {str(e)}", exc_info=True)
                messages.error(request, f"更新评价时出错: {str(e)}")
        else:
            logger.warning(f"编辑评价表单验证失败: {form.errors}")
            logger.warning(f"编辑评价图片表单验证失败: {formset.errors}")
    else:
        form = ProductReviewForm(instance=review)
        formset = ReviewImageFormSet(instance=review)
    
    return render(request, 'products/edit_review.html', {
        'form': form,
        'formset': formset,
        'review': review
    })

@login_required
def delete_review(request, review_id):
    review = get_object_or_404(ProductReview, id=review_id, user=request.user)
    product_id = review.product.id
    
    if request.method == 'POST':
        review.delete()
        return redirect('products:product_detail', product_id=product_id)
    
    return render(request, 'products/delete_review.html', {'review': review})

def product_reviews(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    reviews = ProductReview.objects.filter(product=product).select_related('user')
    
    page = request.GET.get('page', 1)
    paginator = Paginator(reviews, 10)
    reviews = paginator.get_page(page)
    
    return render(request, 'products/review_list.html', {
        'product': product,
        'reviews': reviews
    })

@login_required
def like_review(request, review_id):
    review = get_object_or_404(ProductReview, id=review_id)
    
    if request.user in review.likes.all():
        review.likes.remove(request.user)
    else:
        review.likes.add(request.user)
    
    return JsonResponse({
        'likes_count': review.likes.count()
    })

def spider_data(request):
    """显示爬虫数据"""
    products = Product.objects.all().order_by('-id')[:50]  # 显示最新的50条数据
    context = {
        'products': products,
        'total_count': Product.objects.count(),
        'title': '爬虫数据'
    }
    return render(request, 'products/spider_data.html', context)

def category_list(request):
    """查看所有商品分类"""
    categories = Category.objects.all()
    return render(request, 'products/category_list.html', {
        'categories': categories
    })

@login_required
def cart_test(request):
    """购物车测试视图"""
    logger = logging.getLogger(__name__)
    logger.info(f"购物车测试视图请求: 用户={request.user.username}")
    
    # 处理清空购物车请求
    if request.method == 'POST' and request.POST.get('action') == 'clear_cart':
        try:
            cart = Cart.objects.get(user=request.user)
            cart_items = cart.items.all()
            count = cart_items.count()
            cart_items.delete()
            logger.info(f"已清空用户 {request.user.username} 的购物车，删除了 {count} 个项目")
            messages.success(request, f"已清空购物车，删除了 {count} 个项目")
        except Cart.DoesNotExist:
            logger.info(f"用户 {request.user.username} 没有购物车，无需清空")
            messages.info(request, "购物车为空，无需清空")
        except Exception as e:
            logger.error(f"清空购物车时出错: {str(e)}", exc_info=True)
            messages.error(request, f"清空购物车时出错: {str(e)}")
        
        return redirect('products:cart_test')
    
    try:
        # 获取或创建购物车
        cart, created = Cart.objects.get_or_create(user=request.user)
        if created:
            logger.info(f"为用户 {request.user.username} 创建了新的购物车")
        else:
            logger.info(f"找到用户 {request.user.username} 的购物车 (ID: {cart.id})")
        
        # 获取购物车项目
        cart_items = CartItem.objects.filter(cart=cart).select_related('product')
        logger.info(f"购物车项目数量: {cart_items.count()}")
        
        # 获取可用商品
        available_products = Product.objects.filter(is_active=True, stock__gt=0)[:9]
        
        # 计算总价
        total = cart.total_price
        logger.info(f"购物车总价: {total}")
        
        context = {
            'cart': cart,
            'cart_items': cart_items,
            'total': total,
            'available_products': available_products
        }
        
        return render(request, 'products/cart_test.html', context)
    except Exception as e:
        logger.error(f"购物车测试视图出错: {str(e)}", exc_info=True)
        messages.error(request, f"获取购物车时出错: {str(e)}")
        return redirect('products:product_list')
