import os
import django
import random
from decimal import Decimal
from django.utils.text import slugify

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_system.settings')
django.setup()

from products.models import Product, Category
from django.contrib.auth import get_user_model

User = get_user_model()

def create_test_products():
    """创建测试商品数据"""
    
    # 确保有管理员用户
    admin_user, created = User.objects.get_or_create(
        username='admin',
        defaults={
            'email': 'admin@example.com',
            'is_staff': True,
            'is_superuser': True
        }
    )
    
    if created:
        admin_user.set_password('admin123')
        admin_user.save()
        print("创建管理员用户: admin (密码: admin123)")
    
    # 创建或获取商品类别
    categories = {
        '手机数码': '最新的手机和数码产品',
        '电脑办公': '办公电脑和配件',
        '家用电器': '各种家用电器',
        '服装鞋包': '时尚服装和鞋包',
        '食品生鲜': '新鲜食品和零食',
        '图书音像': '书籍、音乐和电影',
        '美妆个护': '化妆品和个人护理',
        '运动户外': '运动装备和户外用品'
    }
    
    category_objects = {}
    for name, description in categories.items():
        category, created = Category.objects.get_or_create(
            name=name,
            defaults={'description': description, 'slug': slugify(name)}
        )
        category_objects[name] = category
        if created:
            print(f"创建类别: {name}")
    
    # 定义测试商品
    test_products = [
        # 手机数码
        {
            'name': 'iPhone 15 Pro Max',
            'description': '最新款iPhone，搭载A17芯片，256GB存储',
            'price': Decimal('8999.00'),
            'stock': 50,
            'category': category_objects['手机数码']
        },
        {
            'name': '华为Mate 60 Pro',
            'description': '华为最新旗舰手机，搭载麒麟9000S芯片',
            'price': Decimal('6999.00'),
            'stock': 30,
            'category': category_objects['手机数码']
        },
        {
            'name': '小米14 Ultra',
            'description': '小米影像旗舰，搭载骁龙8 Gen 3处理器',
            'price': Decimal('5999.00'),
            'stock': 80,
            'category': category_objects['手机数码']
        },
        {
            'name': 'OPPO Find X7 Ultra',
            'description': '哈苏专业影像系统，搭载天玑9300处理器',
            'price': Decimal('5499.00'),
            'stock': 60,
            'category': category_objects['手机数码']
        },
        {
            'name': 'vivo X100 Pro',
            'description': '蔡司光学镜头，搭载天玑9300处理器',
            'price': Decimal('5299.00'),
            'stock': 70,
            'category': category_objects['手机数码']
        },
        
        # 电脑办公
        {
            'name': 'MacBook Pro 16英寸',
            'description': 'M3 Max芯片，32GB内存，1TB固态硬盘',
            'price': Decimal('19999.00'),
            'stock': 20,
            'category': category_objects['电脑办公']
        },
        {
            'name': '联想ThinkPad X1 Carbon',
            'description': '第12代，Intel i7处理器，16GB内存，512GB SSD',
            'price': Decimal('12999.00'),
            'stock': 25,
            'category': category_objects['电脑办公']
        },
        {
            'name': '戴尔XPS 15',
            'description': 'Intel i9处理器，32GB内存，1TB SSD，NVIDIA RTX 3050Ti',
            'price': Decimal('15999.00'),
            'stock': 15,
            'category': category_objects['电脑办公']
        },
        {
            'name': '华硕ROG幻16游戏本',
            'description': 'Intel i9处理器，32GB内存，2TB SSD，RTX 4080显卡',
            'price': Decimal('19999.00'),
            'stock': 10,
            'category': category_objects['电脑办公']
        },
        
        # 家用电器
        {
            'name': '海尔智能冰箱',
            'description': '对开门设计，风冷无霜，智能控温，500L容量',
            'price': Decimal('4999.00'),
            'stock': 30,
            'category': category_objects['家用电器']
        },
        {
            'name': '美的空调',
            'description': '1.5匹变频空调，智能控制，节能省电',
            'price': Decimal('2999.00'),
            'stock': 50,
            'category': category_objects['家用电器']
        },
        {
            'name': '戴森吸尘器V12',
            'description': '无线手持吸尘器，强劲吸力，多种吸头',
            'price': Decimal('3999.00'),
            'stock': 40,
            'category': category_objects['家用电器']
        },
        {
            'name': '松下洗衣机',
            'description': '10公斤全自动滚筒洗衣机，智能投放，除菌洗',
            'price': Decimal('3499.00'),
            'stock': 35,
            'category': category_objects['家用电器']
        },
        
        # 服装鞋包
        {
            'name': '耐克Air Jordan 1',
            'description': '经典篮球鞋，高帮设计，多种配色',
            'price': Decimal('1299.00'),
            'stock': 100,
            'category': category_objects['服装鞋包']
        },
        {
            'name': '阿迪达斯三叶草卫衣',
            'description': '经典款卫衣，舒适面料，多种颜色可选',
            'price': Decimal('699.00'),
            'stock': 150,
            'category': category_objects['服装鞋包']
        },
        {
            'name': '优衣库保暖内衣',
            'description': 'HEATTECH系列，轻薄保暖，多种颜色可选',
            'price': Decimal('199.00'),
            'stock': 200,
            'category': category_objects['服装鞋包']
        },
        {
            'name': '古驰GG Marmont手袋',
            'description': '经典款式，优质皮革，多种颜色可选',
            'price': Decimal('12999.00'),
            'stock': 10,
            'category': category_objects['服装鞋包']
        },
        
        # 食品生鲜
        {
            'name': '五常大米5kg',
            'description': '东北五常大米，自然生长，无添加',
            'price': Decimal('99.00'),
            'stock': 200,
            'category': category_objects['食品生鲜']
        },
        {
            'name': '新鲜水果礼盒',
            'description': '精选新鲜水果，包含苹果、橙子、猕猴桃等',
            'price': Decimal('199.00'),
            'stock': 50,
            'category': category_objects['食品生鲜']
        },
        {
            'name': '进口牛排套餐',
            'description': '澳洲和牛，精选部位，真空包装',
            'price': Decimal('399.00'),
            'stock': 30,
            'category': category_objects['食品生鲜']
        },
        {
            'name': '坚果礼盒',
            'description': '混合坚果，包含腰果、杏仁、核桃等',
            'price': Decimal('159.00'),
            'stock': 100,
            'category': category_objects['食品生鲜']
        },
        
        # 图书音像
        {
            'name': '《人类简史》',
            'description': '尤瓦尔·赫拉利著，讲述人类发展历程',
            'price': Decimal('59.90'),
            'stock': 100,
            'category': category_objects['图书音像']
        },
        {
            'name': '《三体》全集',
            'description': '刘慈欣著，雨果奖获奖作品，科幻小说',
            'price': Decimal('149.00'),
            'stock': 80,
            'category': category_objects['图书音像']
        },
        {
            'name': '《金融的本质》',
            'description': '解析金融市场运作原理，投资必读',
            'price': Decimal('79.00'),
            'stock': 50,
            'category': category_objects['图书音像']
        },
        
        # 美妆个护
        {
            'name': '兰蔻小黑瓶精华',
            'description': '抗衰老精华，改善肌肤纹理',
            'price': Decimal('899.00'),
            'stock': 50,
            'category': category_objects['美妆个护']
        },
        {
            'name': '雅诗兰黛双棕瓶',
            'description': '修护精华，提亮肤色，改善细纹',
            'price': Decimal('1099.00'),
            'stock': 40,
            'category': category_objects['美妆个护'],
            'is_featured': True
        },
        {
            'name': '资生堂红腰子',
            'description': '紧致精华，改善肌肤弹性',
            'price': Decimal('799.00'),
            'stock': 60,
            'category': category_objects['美妆个护']
        },
        
        # 运动户外
        {
            'name': '探路者户外帐篷',
            'description': '2-3人自动帐篷，防雨防风，轻便易携',
            'price': Decimal('599.00'),
            'stock': 30,
            'category': category_objects['运动户外']
        },
        {
            'name': '小米智能手环8',
            'description': '心率监测，睡眠分析，运动记录',
            'price': Decimal('249.00'),
            'stock': 100,
            'category': category_objects['运动户外'],
            'is_featured': True
        },
        {
            'name': '李宁跑步鞋',
            'description': '轻量缓震，透气舒适，多种颜色可选',
            'price': Decimal('399.00'),
            'stock': 80,
            'category': category_objects['运动户外']
        }
    ]
    
    # 创建商品
    created_count = 0
    for product_data in test_products:
        # 检查商品是否已存在
        if not Product.objects.filter(name=product_data['name']).exists():
            # 设置默认值
            product_data.setdefault('is_active', True)
            product_data.setdefault('is_featured', False)
            
            # 创建商品
            Product.objects.create(**product_data)
            created_count += 1
            print(f"创建商品: {product_data['name']}")
    
    print(f"\n成功创建 {created_count} 个商品")

if __name__ == "__main__":
    create_test_products() 