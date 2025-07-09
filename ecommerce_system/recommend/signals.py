"""
推荐系统信号处理器

捕获用户行为事件并记录到UserBehavior模型中
"""

from django.db.models.signals import post_save
from django.dispatch import receiver, Signal
from django.contrib.auth.models import User
from products.models import Product, Order, OrderItem, Cart, CartItem, ProductReview
from .models import UserBehavior
import logging

logger = logging.getLogger(__name__)

# 自定义信号
product_viewed = Signal()  # 浏览商品
product_searched = Signal()  # 搜索商品


@receiver(product_viewed)
def record_product_view(sender, user_id, product_id, **kwargs):
    """记录商品浏览行为"""
    try:
        if not user_id or user_id is None:
            return  # 未登录用户不记录
        
        UserBehavior.objects.create(
            user_id=user_id,
            product_id=product_id,
            action_type=UserBehavior.ACTION_VIEW,
            score=1.0  # 默认权重
        )
    except Exception as e:
        logger.error(f"记录商品浏览行为出错: {str(e)}")


@receiver(product_searched)
def record_product_search(sender, user_id, product_id, query=None, **kwargs):
    """记录商品搜索行为"""
    try:
        if not user_id or user_id is None:
            return  # 未登录用户不记录
        
        UserBehavior.objects.create(
            user_id=user_id,
            product_id=product_id,
            action_type=UserBehavior.ACTION_SEARCH,
            score=1.5  # 搜索权重略高
        )
    except Exception as e:
        logger.error(f"记录商品搜索行为出错: {str(e)}")


@receiver(post_save, sender=CartItem)
def record_cart_action(sender, instance, created, **kwargs):
    """记录加入购物车行为"""
    if created and instance.cart and instance.cart.user:
        try:
            UserBehavior.objects.create(
                user=instance.cart.user,
                product=instance.product,
                action_type=UserBehavior.ACTION_CART,
                score=2.0  # 加购权重
            )
        except Exception as e:
            logger.error(f"记录加入购物车行为出错: {str(e)}")


@receiver(post_save, sender=OrderItem)
def record_purchase_action(sender, instance, created, **kwargs):
    """记录购买行为"""
    if created and instance.order and instance.order.user:
        try:
            UserBehavior.objects.create(
                user=instance.order.user,
                product=instance.product,
                action_type=UserBehavior.ACTION_PURCHASE,
                score=5.0  # 购买权重最高
            )
        except Exception as e:
            logger.error(f"记录购买行为出错: {str(e)}")


@receiver(post_save, sender=ProductReview)
def record_rating_action(sender, instance, created, **kwargs):
    """记录评分行为"""
    if instance.user:
        try:
            # 评分权重根据评分高低调整
            score = instance.rating / 5.0 * 3.0
            
            UserBehavior.objects.create(
                user=instance.user,
                product=instance.product,
                action_type=UserBehavior.ACTION_RATE,
                score=score
            )
        except Exception as e:
            logger.error(f"记录评分行为出错: {str(e)}") 