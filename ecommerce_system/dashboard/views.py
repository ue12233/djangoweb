from django.shortcuts import render
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Count, Sum, Q, F, Avg, Max, Min
from django.utils import timezone
from django.http import JsonResponse
from datetime import timedelta, datetime
from products.models import Order, Product, OrderItem, Category
from users.models import User
import json
import pandas as pd
from decimal import Decimal

from .services import DashboardService

# 自定义JSON编码器，处理Decimal类型
class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        return super(DecimalEncoder, self).default(obj)

def is_staff_user(user):
    """检查用户是否为管理员"""
    return user.is_staff

@login_required
@user_passes_test(is_staff_user)
def dashboard(request):
    """管理员仪表盘主页"""
    # 获取时间范围参数
    days = int(request.GET.get('days', 30))
    
    # 获取销售摘要
    sales_summary = DashboardService.get_sales_summary(days=days)
    
    # 获取订单状态摘要
    order_status = DashboardService.get_order_status_summary()
    
    # 获取库存状态
    inventory_status = DashboardService.get_inventory_status()
    
    # 获取客户洞察
    customer_insights = DashboardService.get_customer_insights()
    
    # 获取最近订单
    recent_orders = Order.objects.select_related('user').order_by('-created_at')[:10]
    
    # 获取推荐系统状态
    try:
        from recommend.models import RecommendationBatch, UserRecommendation
        latest_batch = RecommendationBatch.objects.order_by('-started_at').first()
        recommendation_count = UserRecommendation.objects.count()
        recommendation_status = {
            'enabled': True,
            'latest_batch': latest_batch,
            'recommendation_count': recommendation_count
        }
    except:
        recommendation_status = {
            'enabled': False,
            'latest_batch': None,
            'recommendation_count': 0
        }
    
    context = {
        'today_orders_count': sales_summary['order_count'],
        'today_sales': float(sales_summary['total_sales']),
        'today_orders_change': round(float(sales_summary['growth_rate']), 1),
        'today_sales_change': round(float(sales_summary['growth_rate']), 1),
        'active_users_count': customer_insights['active_users'],
        'new_users_count': customer_insights['total_users'],
        'products_count': inventory_status['total_products'],
        'low_stock_count': inventory_status['low_stock'] + inventory_status['out_of_stock'],
        'recent_orders': recent_orders,
        'low_stock_products': inventory_status['low_stock_products'],
        'recommendation_status': recommendation_status
    }
    
    return render(request, 'dashboard/dashboard.html', context)

@login_required
@user_passes_test(is_staff_user)
def sales_report(request):
    """销售报表页面"""
    # 获取时间范围
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)  # 默认显示30天
    
    # 获取请求中的日期范围（如果有）
    if request.GET.get('start_date') and request.GET.get('end_date'):
        try:
            start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d').date()
            end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d').date()
        except ValueError:
            pass
    
    # 计算天数
    days = (end_date - start_date).days + 1
    
    # 获取销售摘要
    sales_summary = DashboardService.get_sales_summary(days=days)
    
    # 获取订单状态摘要
    order_status = DashboardService.get_order_status_summary()
    
    # 获取热门商品
    top_products = DashboardService.get_top_selling_products(limit=10, days=days)
    
    # 处理Decimal类型
    for product in top_products:
        product['price'] = float(product['price'])
        product['total_sales'] = float(product['total_sales'])
    
    # 获取分类销售数据
    category_sales = DashboardService.get_sales_by_category(days=days)
    
    # 处理分类销售数据中的Decimal类型
    for category in category_sales:
        category['total_sales'] = float(category['total_sales'])
        category['percentage'] = float(category['percentage'])
    
    # 准备分类销售图表数据
    category_labels = [item['name'] for item in category_sales]
    category_data = [item['total_sales'] for item in category_sales]
    
    # 计算每个订单状态的销售总额
    # 获取时间范围内的所有订单
    orders = Order.objects.filter(
        created_at__gte=start_date,
        created_at__lte=end_date
    )
    
    # 按状态分组计算总额
    status_totals = {}
    for status in ['pending', 'processing', 'shipped', 'delivered', 'cancelled']:
        status_orders = orders.filter(status=status)
        total = status_orders.aggregate(total=Sum('total_amount'))['total'] or 0
        status_totals[status] = float(total)
    
    # 生成销售趋势数据
    trend_data = []
    trend_labels = []
    
    # 根据日期范围长度决定数据粒度
    delta_days = (end_date - start_date).days
    
    if delta_days <= 31:  # 小于等于31天，按天统计
        current_date = start_date
        while current_date <= end_date:
            date_str = current_date.strftime('%m-%d')
            trend_labels.append(date_str)
            
            # 获取当天订单
            day_orders = orders.filter(
                created_at__date=current_date
            )
            day_total = day_orders.aggregate(total=Sum('total_amount'))['total'] or 0
            trend_data.append(float(day_total))
            
            current_date += timedelta(days=1)
    elif delta_days <= 90:  # 小于等于90天，按周统计
        # 找到起始日期的周一
        start_week = start_date - timedelta(days=start_date.weekday())
        current_week = start_week
        
        while current_week <= end_date:
            week_end = current_week + timedelta(days=6)
            week_label = f"{current_week.strftime('%m-%d')}~{week_end.strftime('%m-%d')}"
            trend_labels.append(week_label)
            
            # 获取本周订单
            week_orders = orders.filter(
                created_at__date__gte=current_week,
                created_at__date__lte=week_end
            )
            week_total = week_orders.aggregate(total=Sum('total_amount'))['total'] or 0
            trend_data.append(float(week_total))
            
            current_week += timedelta(days=7)
    else:  # 大于90天，按月统计
        # 找到起始日期的月初
        current_month = start_date.replace(day=1)
        
        while current_month <= end_date:
            # 计算月末
            if current_month.month == 12:
                next_month = current_month.replace(year=current_month.year + 1, month=1)
            else:
                next_month = current_month.replace(month=current_month.month + 1)
            month_end = next_month - timedelta(days=1)
            
            month_label = current_month.strftime('%Y-%m')
            trend_labels.append(month_label)
            
            # 获取本月订单
            month_orders = orders.filter(
                created_at__date__gte=current_month,
                created_at__date__lte=month_end
            )
            month_total = month_orders.aggregate(total=Sum('total_amount'))['total'] or 0
            trend_data.append(float(month_total))
            
            current_month = next_month
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'total_sales': float(sales_summary['total_sales']),
        'total_orders': sales_summary['order_count'],
        'avg_order_value': float(sales_summary['avg_order_value']),
        'status_data': [
            {'status': 'pending', 'count': order_status['pending']['count'], 'total': status_totals['pending']},
            {'status': 'processing', 'count': order_status['processing']['count'], 'total': status_totals['processing']},
            {'status': 'shipped', 'count': order_status['shipped']['count'], 'total': status_totals['shipped']},
            {'status': 'delivered', 'count': order_status['delivered']['count'], 'total': status_totals['delivered']},
            {'status': 'cancelled', 'count': order_status['cancelled']['count'], 'total': status_totals['cancelled']},
        ],
        'top_products': top_products,
        'category_sales': category_sales,
        'category_labels': json.dumps(category_labels),
        'category_data': json.dumps(category_data),
        'trend_labels': json.dumps(trend_labels),
        'trend_data': json.dumps(trend_data)
    }
    
    return render(request, 'dashboard/sales_report.html', context)

@login_required
@user_passes_test(is_staff_user)
def sales_report_data(request):
    """获取销售报表数据的API"""
    # 获取时间范围
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)  # 默认显示30天
    
    # 获取请求中的日期范围（如果有）
    if request.GET.get('start_date') and request.GET.get('end_date'):
        try:
            start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d').date()
            end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d').date()
        except ValueError:
            pass
    
    # 计算天数
    days = (end_date - start_date).days + 1
    
    # 获取请求的数据类型
    data_type = request.GET.get('type', 'category')
    
    if data_type == 'category':
        # 分类销售数据
        category_sales = DashboardService.get_sales_by_category(days=days)
        
        return JsonResponse({
            'labels': [item['name'] for item in category_sales],
            'data': [float(item['total_sales']) for item in category_sales]
        })
    
    elif data_type == 'status':
        # 订单状态数据
        order_status = DashboardService.get_order_status_summary()
        
        return JsonResponse({
            'labels': list(order_status.keys()),
            'data': [status['count'] for status in order_status.values()]
        })
    
    return JsonResponse({'error': 'Invalid data type'}, status=400)

@login_required
@user_passes_test(is_staff_user)
def product_report(request):
    """商品销售报表"""
    # 获取时间范围
    end_date = timezone.now().date()
    start_date = end_date - timedelta(days=30)  # 默认显示30天
    
    # 获取请求中的日期范围（如果有）
    if request.GET.get('start_date') and request.GET.get('end_date'):
        try:
            start_date = datetime.strptime(request.GET.get('start_date'), '%Y-%m-%d').date()
            end_date = datetime.strptime(request.GET.get('end_date'), '%Y-%m-%d').date()
        except ValueError:
            pass
    
    # 计算天数
    days = (end_date - start_date).days + 1
    
    # 获取热门商品
    top_products = DashboardService.get_top_selling_products(limit=20, days=days)
    
    # 处理Decimal类型
    for product in top_products:
        product['price'] = float(product['price'])
        product['total_sales'] = float(product['total_sales'])
    
    # 获取库存状态
    inventory_status = DashboardService.get_inventory_status()
    
    context = {
        'start_date': start_date,
        'end_date': end_date,
        'product_sales': top_products,
        'total_products': inventory_status['total_products'],
        'low_stock_products': inventory_status['low_stock'],
        'out_of_stock_products': inventory_status['out_of_stock']
    }
    
    return render(request, 'dashboard/product_report.html', context)

@login_required
@user_passes_test(is_staff_user)
def customer_report(request):
    """客户分析报表"""
    # 获取时间范围
    days = int(request.GET.get('days', 30))
    interval = request.GET.get('interval', 'day')
    
    # 获取用户增长趋势
    user_acquisition = DashboardService.get_user_acquisition(days=days, interval=interval)
    
    # 获取客户洞察
    customer_insights = DashboardService.get_customer_insights()
    
    context = {
        'user_acquisition': user_acquisition,
        'user_acquisition_data': json.dumps([item['new_users'] for item in user_acquisition]),
        'user_acquisition_labels': json.dumps([item['date'] for item in user_acquisition]),
        'total_users': customer_insights['total_users'],
        'active_users': customer_insights['active_users'],
        'activity_rate': float(customer_insights['activity_rate']),
        'avg_orders_per_user': float(customer_insights['avg_orders_per_user']),
        'repeat_purchase_rate': float(customer_insights['repeat_purchase_rate']),
        'customer_value_distribution': customer_insights['customer_value_distribution'],
        'selected_days': days,
        'selected_interval': interval
    }
    
    return render(request, 'dashboard/customer_report.html', context)

@login_required
@user_passes_test(is_staff_user)
def inventory_report(request):
    """库存报表"""
    # 获取库存状态
    inventory_status = DashboardService.get_inventory_status()
    
    context = {
        'total_products': inventory_status['total_products'],
        'out_of_stock': inventory_status['out_of_stock'],
        'low_stock': inventory_status['low_stock'],
        'healthy_stock': inventory_status['healthy_stock'],
        'low_stock_percentage': float(inventory_status['low_stock_percentage']),
        'low_stock_products': inventory_status['low_stock_products']
    }
    
    return render(request, 'dashboard/inventory_report.html', context)

@login_required
@user_passes_test(is_staff_user)
def api_top_products(request):
    """畅销商品API"""
    try:
        days = int(request.GET.get('days', 30))
        limit = int(request.GET.get('limit', 10))
        
        top_products = DashboardService.get_top_selling_products(limit=limit, days=days)
        
        # 处理Decimal类型
        for product in top_products:
            product['price'] = float(product['price'])
            product['total_sales'] = float(product['total_sales'])
        
        return JsonResponse({
            'success': True,
            'data': top_products
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@login_required
@user_passes_test(is_staff_user)
def api_user_acquisition(request):
    """用户增长趋势API"""
    try:
        days = int(request.GET.get('days', 30))
        interval = request.GET.get('interval', 'day')
        
        user_acquisition = DashboardService.get_user_acquisition(days=days, interval=interval)
        
        return JsonResponse({
            'success': True,
            'data': user_acquisition
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500)

@login_required
@user_passes_test(is_staff_user)
def api_inventory_status(request):
    """库存状态API"""
    try:
        inventory_status = DashboardService.get_inventory_status()
        
        # 处理Decimal类型
        inventory_status['low_stock_percentage'] = float(inventory_status['low_stock_percentage'])
        
        return JsonResponse({
            'success': True,
            'data': inventory_status
        })
        
    except Exception as e:
        return JsonResponse({
            'success': False,
            'error': str(e)
        }, status=500) 