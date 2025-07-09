from django.shortcuts import render
from products.models import Category, Product

def home_view(request):
    """
    首页视图，显示商品分类和精选商品
    """
    # 获取所有分类
    categories = Category.objects.all()[:4]  # 限制显示4个分类
    
    # 获取精选商品（这里简单地获取最新的6个商品）
    featured_products = Product.objects.filter(is_active=True).order_by('-created_at')[:6]
    
    context = {
        'categories': categories,
        'featured_products': featured_products,
    }
    
    return render(request, 'home.html', context) 