from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Sum, Q
from django.utils import timezone
from datetime import timedelta
from products.models import Order, Product
from users.models import User

@login_required
@user_passes_test(lambda u: u.is_staff)
def dashboard(request):
    # 获取今日数据
    today = timezone.now().date()
    yesterday = today - timedelta(days=1)
    
    # 今日订单数和销售额
    today_orders = Order.objects.filter(created_at__date=today)
    today_orders_count = today_orders.count()
    today_sales = today_orders.aggregate(total=Sum('total_amount'))['total'] or 0
    
    # 昨日订单数和销售额
    yesterday_orders = Order.objects.filter(created_at__date=yesterday)
    yesterday_orders_count = yesterday_orders.count()
    yesterday_sales = yesterday_orders.aggregate(total=Sum('total_amount'))['total'] or 0
    
    # 计算环比变化
    today_orders_change = ((today_orders_count - yesterday_orders_count) / yesterday_orders_count * 100) if yesterday_orders_count > 0 else 0
    today_sales_change = ((today_sales - yesterday_sales) / yesterday_sales * 100) if yesterday_sales > 0 else 0
    
    # 用户统计
    active_users_count = User.objects.filter(is_active=True).count()
    new_users_count = User.objects.filter(date_joined__gte=today - timedelta(days=7)).count()
    
    # 商品统计
    products_count = Product.objects.count()
    low_stock_products = Product.objects.filter(stock__lt=10)
    low_stock_count = low_stock_products.count()
    
    # 最近订单
    recent_orders = Order.objects.select_related('user').order_by('-created_at')[:10]
    
    # 销售趋势数据（最近7天）
    sales_data = []
    sales_dates = []
    for i in range(6, -1, -1):
        date = today - timedelta(days=i)
        daily_sales = Order.objects.filter(
            created_at__date=date,
            status='completed'
        ).aggregate(total=Sum('total_amount'))['total'] or 0
        sales_data.append(float(daily_sales))
        sales_dates.append(date.strftime('%m-%d'))
    
    context = {
        'today_orders_count': today_orders_count,
        'today_sales': today_sales,
        'today_orders_change': round(today_orders_change, 1),
        'today_sales_change': round(today_sales_change, 1),
        'active_users_count': active_users_count,
        'new_users_count': new_users_count,
        'products_count': products_count,
        'low_stock_count': low_stock_count,
        'recent_orders': recent_orders,
        'low_stock_products': low_stock_products,
        'sales_data': sales_data,
        'sales_dates': sales_dates,
    }
    
    return render(request, 'admin/dashboard.html', context) 