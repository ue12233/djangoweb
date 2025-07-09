#!/usr/bin/env python
"""
购物车功能测试脚本
"""
import os
import sys
import django
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_system.settings')

try:
    django.setup()
    logger.info("Django环境设置成功")
except Exception as e:
    logger.error(f"Django环境设置失败: {str(e)}")
    sys.exit(1)

# 导入模型和服务
try:
    from django.contrib.auth.models import User
    from products.models import Product, Cart, CartItem
    from products.services import CartService
except ImportError as e:
    logger.error(f"导入模块失败: {str(e)}")
    sys.exit(1)

def test_cart():
    """测试购物车功能"""
    try:
        # 检查是否有测试用户
        try:
            test_user = User.objects.get(username='testuser')
            logger.info(f"找到测试用户: {test_user.username}")
        except User.DoesNotExist:
            logger.info("创建测试用户")
            test_user = User.objects.create_user(
                username='testuser',
                email='test@example.com',
                password='test123456'
            )
        
        # 检查是否有商品
        products = Product.objects.all()
        if not products.exists():
            logger.error("没有找到任何商品，请先创建商品")
            return False
        
        # 获取第一个商品进行测试
        test_product = products.first()
        logger.info(f"使用商品进行测试: {test_product.name} (ID: {test_product.id})")
        
        # 清空购物车
        Cart.objects.filter(user=test_user).delete()
        logger.info("已清空购物车")
        
        # 测试添加商品到购物车
        logger.info(f"添加商品到购物车: {test_product.name}, 数量: 2")
        cart, cart_item = CartService.add_to_cart(test_user, test_product.id, 2)
        
        # 验证购物车项目
        cart_items = CartItem.objects.filter(cart__user=test_user)
        logger.info(f"购物车项目数量: {cart_items.count()}")
        
        for item in cart_items:
            logger.info(f"购物车项目: {item.product.name}, 数量: {item.quantity}")
        
        # 验证购物车总数
        logger.info(f"购物车总项目数: {cart.total_items}")
        logger.info(f"购物车总价: {cart.total_price}")
        
        # 测试更新购物车项目
        if cart_items.exists():
            item = cart_items.first()
            logger.info(f"更新购物车项目: {item.product.name}, 数量从 {item.quantity} 改为 3")
            updated_item = CartService.update_cart_item(test_user, item.id, 3)
            logger.info(f"更新后数量: {updated_item.quantity}")
        
        # 重新获取购物车
        cart = Cart.objects.get(user=test_user)
        logger.info(f"更新后购物车总项目数: {cart.total_items}")
        logger.info(f"更新后购物车总价: {cart.total_price}")
        
        # 检查数据库中的购物车项目
        logger.info("检查数据库中的购物车项目:")
        cart_items_db = CartItem.objects.filter(cart__user=test_user).select_related('product')
        for item in cart_items_db:
            logger.info(f"ID: {item.id}, 商品: {item.product.name}, 数量: {item.quantity}, 小计: {item.total_price}")
        
        # 检查购物车模型的total_items方法
        items_count = sum(item.quantity for item in cart_items_db)
        logger.info(f"手动计算购物车项目总数: {items_count}")
        logger.info(f"模型计算购物车项目总数: {cart.total_items}")
        
        if items_count != cart.total_items:
            logger.error(f"购物车项目总数不匹配: 手动计算 {items_count} vs 模型计算 {cart.total_items}")
        
        return True
    except Exception as e:
        logger.error(f"测试购物车功能时出错: {str(e)}", exc_info=True)
        return False

if __name__ == "__main__":
    logger.info("开始测试购物车功能")
    success = test_cart()
    if success:
        logger.info("购物车功能测试完成")
    else:
        logger.error("购物车功能测试失败")
        sys.exit(1) 