import os
import django
import logging
import sys
from dotenv import load_dotenv

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# 加载环境变量
load_dotenv()

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_system.settings')
try:
    django.setup()
    logger.info("Django环境设置成功")
except Exception as e:
    logger.error(f"Django环境设置失败: {str(e)}")
    sys.exit(1)

# 在设置环境后再导入其他模块
try:
    from django.core.files import File
    from django.contrib.auth.models import User
    from products.models import Category, Product, Cart, CartItem
    from users.models import Profile
except ImportError as e:
    logger.error(f"导入模块失败: {str(e)}")
    sys.exit(1)

def create_test_data():
    """创建测试数据"""
    try:
        logger.info("开始创建测试数据")
        
        # 检查测试用户是否已存在
        test_user, created = User.objects.get_or_create(
            username='testuser',
            defaults={
                'email': 'test@example.com',
                'password': 'test123456'
            }
        )
        
        if created:
            # 如果是新创建的用户，设置密码
            test_user.set_password('test123456')
            test_user.save()
            logger.info("创建了新的测试用户")
        else:
            logger.info("测试用户已存在，跳过创建")
        
        # 更新用户资料
        test_user.profile.phone_number = '13800138000'
        test_user.profile.address = '北京市朝阳区测试街道123号'
        test_user.profile.save()
        logger.info("更新了测试用户资料")
        
        # 创建商品分类
        categories = [
            {'name': '早餐', 'description': '营养丰富的早餐选择'},
            {'name': '午餐', 'description': '美味可口的午餐套餐'},
            {'name': '晚餐', 'description': '丰盛的晚餐选择'},
            {'name': '饮品', 'description': '各种饮品和小吃'},
        ]
        
        created_categories = []
        for cat_data in categories:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults=cat_data
            )
            created_categories.append(category)
            if created:
                logger.info(f"创建了分类: {category.name}")
            else:
                logger.info(f"分类已存在: {category.name}")
        
        # 创建商品
        products = [
            {
                'name': '营养早餐套餐',
                'description': '包含牛奶、面包、鸡蛋的营养早餐',
                'price': 15.00,
                'stock': 100,
                'category': created_categories[0]
            },
            {
                'name': '商务午餐套餐',
                'description': '包含主食、配菜、汤品的商务午餐',
                'price': 25.00,
                'stock': 50,
                'category': created_categories[1]
            },
            {
                'name': '家庭晚餐套餐',
                'description': '适合全家人享用的丰盛晚餐',
                'price': 88.00,
                'stock': 30,
                'category': created_categories[2]
            },
            {
                'name': '鲜榨果汁',
                'description': '新鲜水果现榨的果汁',
                'price': 12.00,
                'stock': 200,
                'category': created_categories[3]
            },
            {
                'name': '咖啡套餐',
                'description': '美式咖啡配甜点',
                'price': 18.00,
                'stock': 150,
                'category': created_categories[3]
            }
        ]
        
        created_products = []
        for product_data in products:
            product, created = Product.objects.get_or_create(
                name=product_data['name'],
                defaults=product_data
            )
            created_products.append(product)
            if created:
                logger.info(f"创建了商品: {product.name}")
            else:
                logger.info(f"商品已存在: {product.name}")
        
        # 为测试用户创建购物车（如果不存在）
        cart, created = Cart.objects.get_or_create(user=test_user)
        if created:
            logger.info("为测试用户创建了购物车")
        else:
            logger.info("测试用户购物车已存在")
        
        # 添加一些商品到购物车
        for product in created_products[:2]:  # 添加前两个商品到购物车
            cart_item, created = CartItem.objects.get_or_create(
                cart=cart,
                product=product,
                defaults={'quantity': 2}
            )
            if created:
                logger.info(f"添加商品到购物车: {product.name} x 2")
            else:
                logger.info(f"商品已在购物车中: {product.name}")
        
        logger.info("测试数据创建完成！")
        logger.info(f"创建了 {len(created_categories)} 个分类")
        logger.info(f"创建了 {len(created_products)} 个商品")
        logger.info(f"测试用户: testuser (密码: test123456)")
        
        return True
    except Exception as e:
        logger.error(f"创建测试数据时出错: {str(e)}", exc_info=True)
        return False

if __name__ == '__main__':
    success = create_test_data()
    if not success:
        sys.exit(1) 