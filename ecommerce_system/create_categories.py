import os
import django
from django.utils.text import slugify

# 设置Django环境
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ecommerce_system.settings')
django.setup()

from products.models import Category

def create_categories():
    """创建商品类别"""
    
    # 定义要创建的类别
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
    
    created_count = 0
    for name, description in categories.items():
        category, created = Category.objects.get_or_create(
            name=name,
            defaults={
                'description': description
            }
        )
        
        if created:
            created_count += 1
            print(f"创建类别: {name}")
        else:
            print(f"类别已存在: {name}")
    
    print(f"\n成功创建 {created_count} 个商品类别")
    print(f"当前共有 {Category.objects.count()} 个商品类别")

if __name__ == "__main__":
    create_categories() 