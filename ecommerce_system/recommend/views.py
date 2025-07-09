from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.http import require_GET
from products.models import Product
from .models import UserRecommendation, RecommendationBatch, UserBehavior
from .ml_engine import get_recommendations_for_user, PopularityRecommender
from .signals import product_viewed, product_searched


@require_GET
def get_recommendations(request, limit=8):
    """获取推荐商品的API视图，所有用户可访问"""
    user_id = request.user.id if request.user.is_authenticated else None
    
    recommendations = get_recommendations_for_user(user_id=user_id, limit=limit)
    
    # 构建响应数据
    data = []
    for rec in recommendations:
        product = rec['product']
        data.append({
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'image': product.image.url if product.image else None,
            'category': product.category.name if product.category else '',
            'score': rec['score'],
            'reason': rec['reason']
        })
    
    return JsonResponse({'recommendations': data})


@require_GET
def home_recommendations(request):
    """获取首页推荐商品的API视图，所有用户可访问"""
    user_id = request.user.id if request.user.is_authenticated else None
    limit = request.GET.get('limit', 6)
    
    # 尝试转换为整数
    try:
        limit = int(limit)
    except:
        limit = 6
        
    recommendations = get_recommendations_for_user(user_id=user_id, limit=limit)
    
    # 构建响应数据
    data = []
    for rec in recommendations:
        product = rec['product']
        data.append({
            'id': product.id,
            'name': product.name,
            'price': float(product.price),
            'image': product.image.url if product.image else None,
            'category': product.category.name if product.category else '',
            'average_rating': float(product.average_rating) if product.average_rating else 0.0,
            'sales_count': product.sales_count or 0,
            'score': rec['score'],
            'reason': rec['reason']
        })
    
    return JsonResponse({'recommendations': data})


def index(request):
    """推荐系统首页，所有用户可访问"""
    return render(request, 'recommend/index.html')

@login_required
@user_passes_test(lambda u: u.is_superuser)
def dashboard(request):
    """推荐系统管理面板，仅超级用户可访问"""
    user_id = request.user.id
    
    # 获取用户的推荐商品
    user_recommendations = UserRecommendation.objects.filter(
        user_id=user_id
    ).select_related('product').order_by('-score')[:20]
    
    # 获取热门商品
    recommender = PopularityRecommender()
    popular_products = recommender.get_popular_products(limit=10)
    
    # 获取用户行为统计
    view_count = UserBehavior.objects.filter(
        user_id=user_id, 
        action_type='view'
    ).count()
    
    cart_count = UserBehavior.objects.filter(
        user_id=user_id, 
        action_type='cart'
    ).count()
    
    purchase_count = UserBehavior.objects.filter(
        user_id=user_id, 
        action_type='purchase'
    ).count()
    
    # 获取最近的推荐批次
    recent_batches = RecommendationBatch.objects.order_by('-started_at')[:5]
    
    context = {
        'user_recommendations': user_recommendations,
        'popular_products': popular_products,
        'user_stats': {
            'view_count': view_count,
            'cart_count': cart_count,
            'purchase_count': purchase_count,
        },
        'recent_batches': recent_batches,
    }
    
    return render(request, 'recommend/dashboard.html', context)


def record_view(request, product_id):
    """记录用户浏览商品行为，所有用户可访问"""
    user_id = request.user.id if request.user.is_authenticated else None
    
    if user_id:
        # 发送信号
        product_viewed.send(
            sender=__name__,
            user_id=user_id,
            product_id=product_id
        )
    
    return JsonResponse({'status': 'success'})


def record_search(request, product_id, query=None):
    """记录用户搜索商品行为，所有用户可访问"""
    user_id = request.user.id if request.user.is_authenticated else None
    
    if user_id:
        # 发送信号
        product_searched.send(
            sender=__name__,
            user_id=user_id,
            product_id=product_id,
            query=query
        )
    
    return JsonResponse({'status': 'success'}) 