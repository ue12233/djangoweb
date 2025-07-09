from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from django.core.validators import MinValueValidator, MaxValueValidator, FileExtensionValidator
from django.core.exceptions import ValidationError
from ecommerce_system.base_models import TimeStampedModel, ActiveModel, NamedModel
import os
import uuid
from django.contrib.auth import get_user_model
from django.db.models import Avg

User = get_user_model()

def validate_image_size(value):
    filesize = value.size
    if filesize > 5 * 1024 * 1024:  # 5MB
        raise ValidationError("图片大小不能超过5MB")

def product_image_path(instance, filename):
    # 生成文件名：products/分类名/随机ID_文件名
    ext = filename.split('.')[-1]
    random_id = uuid.uuid4().hex[:8]
    if instance.id:
        file_id = str(instance.id)
    else:
        file_id = random_id
        
    if hasattr(instance, 'name') and instance.name:
        name_part = instance.name.replace(' ', '_')[:30]  # 限制名称长度
    else:
        name_part = random_id
        
    filename = f"{file_id}_{name_part}.{ext}"
    
    # 确保分类存在
    category_name = 'uncategorized'
    if hasattr(instance, 'category') and instance.category and hasattr(instance.category, 'name'):
        category_name = instance.category.name
        
    return os.path.join('products', category_name, filename)

class Category(NamedModel, TimeStampedModel):
    """商品分类"""
    description = models.TextField(blank=True)
    
    class Meta:
        verbose_name_plural = "Categories"
        ordering = ['name']

class Product(NamedModel, ActiveModel):
    """商品模型"""
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)])
    stock = models.PositiveIntegerField(default=0)
    image = models.ImageField(
        upload_to=product_image_path,
        null=True,
        blank=True,
        validators=[
            FileExtensionValidator(allowed_extensions=['jpg', 'jpeg', 'png', 'gif']),
            validate_image_size
        ]
    )
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True)
    sales_count = models.PositiveIntegerField(default=0)
    
    @property
    def average_rating(self):
        """计算商品平均评分"""
        result = self.reviews.aggregate(avg_rating=Avg('rating'))
        return result['avg_rating'] or 0
    
    @property
    def review_count(self):
        """获取评价数量"""
        return self.reviews.count()

    def get_rating_percentage(self, rating):
        """获取特定评分的百分比"""
        total = self.review_count
        if total == 0:
            return 0
        count = self.reviews.filter(rating=rating).count()
        return (count / total) * 100

    def clean(self):
        if self.stock < 0:
            raise ValidationError({'stock': '库存不能为负数'})
        if self.price < 0:
            raise ValidationError({'price': '价格不能为负数'})

    def save(self, *args, **kwargs):
        # 如果添加了图片，确保商品是激活状态
        if self.image:
            self.is_active = True
        self.full_clean()
        super().save(*args, **kwargs)

    class Meta:
        ordering = ['-created_at']

class ProductReview(models.Model):
    """商品评价模型"""
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='product_reviews')
    rating = models.IntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        help_text="评分(1-5)"
    )
    comment = models.TextField(help_text="评价内容")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_verified_purchase = models.BooleanField(default=False, help_text="是否已购买验证")
    
    class Meta:
        verbose_name = "商品评价"
        verbose_name_plural = "商品评价"
        ordering = ['-created_at']
        unique_together = ['product', 'user']  # 每个用户只能评价一次
    
    def __str__(self):
        return f"{self.user.username} 对 {self.product.name} 的评价"
    
    def save(self, *args, **kwargs):
        # 检查用户是否购买过该商品
        if not self.is_verified_purchase:
            from orders.models import OrderItem
            self.is_verified_purchase = OrderItem.objects.filter(
                order__user=self.user,
                product=self.product,
                order__status='delivered'
            ).exists()
        super().save(*args, **kwargs)

class ReviewImage(models.Model):
    """评价图片模型"""
    review = models.ForeignKey(ProductReview, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='review_images/')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "评价图片"
        verbose_name_plural = "评价图片"
    
    def __str__(self):
        return f"{self.review.user.username} 的评价图片"

class Cart(TimeStampedModel):
    """购物车"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='cart')

    @property
    def total_items(self):
        """返回购物车中的商品总数"""
        try:
            return sum(item.quantity for item in self.items.all())
        except Exception:
            return 0
    
    @property
    def total_price(self):
        """返回购物车中所有商品的总价"""
        try:
            return sum(item.product.price * item.quantity for item in self.items.all())
        except Exception:
            return 0

    def __str__(self):
        return f'Cart for {self.user.username}'

class CartItem(TimeStampedModel):
    """购物车项目"""
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)

    @property
    def total_price(self):
        return self.product.price * self.quantity

    class Meta:
        unique_together = ('cart', 'product')

    def __str__(self):
        return f'{self.quantity} x {self.product.name} in {self.cart}'

class Order(TimeStampedModel):
    """订单"""
    STATUS_CHOICES = [
        ('pending', '待处理'),
        ('processing', '处理中'),
        ('shipped', '已发货'),
        ('delivered', '已送达'),
        ('cancelled', '已取消'),
    ]

    order_number = models.CharField(max_length=20, unique=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    shipping_address = models.TextField()
    contact_phone = models.CharField(max_length=20)
    notes = models.TextField(blank=True, null=True)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)

    def save(self, *args, **kwargs):
        if not self.order_number:
            self.order_number = f'ORD-{uuid.uuid4().hex[:8].upper()}'
        super().save(*args, **kwargs)

    @property
    def total_items(self):
        return sum(item.quantity for item in self.items.all())

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.order_number

class OrderItem(models.Model):
    """订单项目"""
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def total_price(self):
        return self.price * self.quantity

    def __str__(self):
        return f'{self.quantity} x {self.product.name} in {self.order}'
