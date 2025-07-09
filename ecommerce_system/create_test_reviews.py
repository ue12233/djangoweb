import os
import django
import random
from datetime import timedelta

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_system.settings')
django.setup()

from django.utils import timezone
from django.contrib.auth import get_user_model
from products.models import Product, ProductReview
from django.db.models import Count
from django.db import connection

User = get_user_model()

# 评价内容模板
REVIEW_TEMPLATES = [
    # 5星评价
    [
        "非常满意的一次购物体验，商品质量超出预期，物流也很快。",
        "这个商品太棒了！做工精细，质量上乘，值得推荐给所有人。",
        "价格实惠，质量可靠，客服态度也很好，五星好评！",
        "收到货后非常惊喜，比图片上看起来还要好，非常满意。",
        "使用了一段时间，效果很好，非常耐用，绝对物超所值。"
    ],
    # 4星评价
    [
        "商品质量不错，符合描述，就是物流稍微有点慢。",
        "总体来说很满意，有一些小细节可以改进，但不影响使用。",
        "性价比很高，虽然有些小瑕疵，但考虑到价格还是很值得的。",
        "商品很好，就是包装简单了点，好在没有损坏。",
        "功能齐全，使用方便，就是外观设计可以再精致一些。"
    ],
    # 3星评价
    [
        "一般般吧，不算特别好但也不差，符合这个价位的水平。",
        "商品基本符合描述，但有些地方与预期有差距。",
        "质量还行，但性价比不是很高，感觉有点贵了。",
        "外观不错，但使用起来不是很方便，需要改进。",
        "收到的商品有轻微瑕疵，但不影响使用，客服态度还不错。"
    ],
    # 2星评价
    [
        "不太满意，商品与描述有较大差距，不推荐购买。",
        "质量一般，使用没多久就出现问题，有点失望。",
        "价格不便宜，但质量和做工都很一般，不值这个价。",
        "收到的商品有明显瑕疵，客服处理态度也不是很好。",
        "功能不全，使用体验较差，不符合商品描述。"
    ],
    # 1星评价
    [
        "非常失望，质量太差了，完全不值这个价格。",
        "收到的商品有严重损坏，联系客服也没有得到妥善解决。",
        "商品与描述完全不符，感觉被欺骗了，强烈不推荐。",
        "使用几天就坏了，质量太差，纯属浪费钱。",
        "最差的一次购物体验，商品质量差，物流慢，客服态度也差。"
    ]
]

def create_test_reviews(num_reviews=50):
    """创建测试评价数据"""
    
    # 获取所有商品
    products = Product.objects.all()
    if not products.exists():
        print("没有找到任何商品，请先创建商品")
        return
    
    # 获取所有用户（排除管理员）
    users = User.objects.filter(is_staff=False)
    if not users.exists():
        print("没有找到普通用户，创建测试用户")
        for i in range(1, 6):
            username = f"testuser{i}"
            email = f"testuser{i}@example.com"
            if not User.objects.filter(username=username).exists():
                User.objects.create_user(username=username, email=email, password="testpassword")
                print(f"创建测试用户: {username}")
        users = User.objects.filter(is_staff=False)
    
    # 获取已有评价数据，避免重复
    existing_reviews = ProductReview.objects.values_list('user_id', 'product_id')
    existing_review_pairs = set((user_id, product_id) for user_id, product_id in existing_reviews)
    
    # 创建评价
    reviews_created = 0
    attempts = 0
    max_attempts = num_reviews * 2  # 设置最大尝试次数，避免无限循环
    
    while reviews_created < num_reviews and attempts < max_attempts:
        attempts += 1
        
        # 随机选择商品和用户
        product = random.choice(products)
        user = random.choice(users)
        
        # 检查该用户是否已经评价过该商品
        if (user.id, product.id) in existing_review_pairs:
            continue
        
        # 随机选择评分（1-5）
        rating = random.randint(1, 5)
        
        # 根据评分选择评价内容
        comment = random.choice(REVIEW_TEMPLATES[5 - rating])
        
        # 创建评价时间
        created_at = timezone.now() - timedelta(days=random.randint(1, 30))
        is_verified = random.choice([True, False])
        
        try:
            # 使用原始SQL插入，绕过模型的save方法
            from django.db import connection
            cursor = connection.cursor()
            cursor.execute(
                """
                INSERT INTO products_productreview 
                (product_id, user_id, rating, comment, created_at, updated_at, is_verified_purchase) 
                VALUES (%s, %s, %s, %s, %s, %s, %s)
                """,
                [
                    product.id, 
                    user.id, 
                    rating, 
                    comment, 
                    created_at, 
                    timezone.now(), 
                    is_verified
                ]
            )
        except Exception as e:
            print(f"创建评价时出错: {str(e)}")
            continue
        
        # 更新已有评价集合
        existing_review_pairs.add((user.id, product.id))
        
        reviews_created += 1
        print(f"创建评价 {reviews_created}/{num_reviews}: 用户 {user.username} 对商品 '{product.name}' 的 {rating}星评价")
    
    print(f"\n成功创建 {reviews_created} 条评价")
    
    # 显示每个商品的评价数量
    product_review_counts = Product.objects.annotate(reviews_count=Count('reviews')).order_by('-reviews_count')[:10]
    print("\n评价最多的商品:")
    for p in product_review_counts:
        print(f"- {p.name}: {p.reviews_count} 条评价")

if __name__ == "__main__":
    # 默认创建50条评价，可以修改这个数字
    create_test_reviews(50) 