from .models import Cart, CartItem
import logging

def cart_processor(request):
    """
    添加购物车计数到上下文中
    """
    logger = logging.getLogger(__name__)
    cart_count = 0
    cart = None
    cart_items = []
    total = 0
    
    if request.user.is_authenticated:
        try:
            # 获取购物车
            cart, created = Cart.objects.get_or_create(user=request.user)
            
            # 获取购物车项目
            cart_items = CartItem.objects.filter(cart=cart).select_related('product')
            
            # 计算购物车项目总数
            cart_count = sum(item.quantity for item in cart_items)
            
            # 计算总价
            total = sum(item.product.price * item.quantity for item in cart_items)
            
            logger.debug(f"用户 {request.user.username} 的购物车: 项目数={cart_count}, 总价={total}")
        except Cart.DoesNotExist:
            logger.debug(f"用户 {request.user.username} 没有购物车")
        except Exception as e:
            logger.error(f"获取购物车信息时出错: {str(e)}", exc_info=True)
    
    return {
        'cart_count': cart_count,
        'cart_items_global': cart_items,
        'cart_total': total,
        'cart_object': cart
    } 