from django.db.models import Sum, Count, Avg, F, Q
from django.utils import timezone
from datetime import timedelta, datetime
import pandas as pd
import numpy as np

from products.models import Product, Category, Order, OrderItem
from users.models import Profile


class DashboardService:
    """仪表盘数据服务，提供各种统计和分析功能"""
    
    @staticmethod
    def get_sales_summary(days=30):
        """获取销售摘要数据
        
        Args:
            days: 统计天数，默认30天
            
        Returns:
            dict: 包含销售总额、订单数量、平均订单价值等信息
        """
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        # 获取时间范围内的订单
        orders = Order.objects.filter(
            created_at__gte=start_date,
            created_at__lte=end_date,
            status__in=['completed', 'processing']  # 只计算已完成和处理中的订单
        )
        
        # 计算总销售额
        total_sales = orders.aggregate(
            total=Sum('total_amount')
        )['total'] or 0
        
        # 订单数量
        order_count = orders.count()
        
        # 平均订单价值
        avg_order_value = total_sales / order_count if order_count > 0 else 0
        
        # 计算同比增长
        previous_start = start_date - timedelta(days=days)
        previous_end = end_date - timedelta(days=days)
        
        previous_orders = Order.objects.filter(
            created_at__gte=previous_start,
            created_at__lte=previous_end,
            status__in=['completed', 'processing']
        )
        
        previous_sales = previous_orders.aggregate(
            total=Sum('total_amount')
        )['total'] or 0
        
        growth_rate = ((total_sales - previous_sales) / previous_sales * 100) if previous_sales > 0 else 0
        
        return {
            'total_sales': total_sales,
            'order_count': order_count,
            'avg_order_value': avg_order_value,
            'growth_rate': growth_rate,
            'period_days': days
        }
    
    @staticmethod
    def get_sales_by_category(days=30):
        """获取各类别销售数据
        
        Args:
            days: 统计天数，默认30天
            
        Returns:
            list: 包含每个类别的销售数据
        """
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        # 获取时间范围内的订单项
        order_items = OrderItem.objects.filter(
            order__created_at__gte=start_date,
            order__created_at__lte=end_date,
            order__status__in=['completed', 'processing']
        ).select_related('product__category')
        
        # 按类别统计销售额
        category_sales = {}
        for item in order_items:
            category = item.product.category
            if category.id not in category_sales:
                category_sales[category.id] = {
                    'id': category.id,
                    'name': category.name,
                    'total_sales': 0,
                    'item_count': 0
                }
            
            category_sales[category.id]['total_sales'] += item.price * item.quantity
            category_sales[category.id]['item_count'] += item.quantity
        
        # 转换为列表并计算百分比
        total_sales = sum(cat['total_sales'] for cat in category_sales.values())
        
        result = []
        for cat in category_sales.values():
            cat['percentage'] = (cat['total_sales'] / total_sales * 100) if total_sales > 0 else 0
            result.append(cat)
        
        # 按销售额排序
        result.sort(key=lambda x: x['total_sales'], reverse=True)
        
        return result
    
    @staticmethod
    def get_top_selling_products(limit=10, days=30):
        """获取畅销商品
        
        Args:
            limit: 返回商品数量，默认10个
            days: 统计天数，默认30天
            
        Returns:
            list: 包含畅销商品信息
        """
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        # 获取时间范围内的订单项
        order_items = OrderItem.objects.filter(
            order__created_at__gte=start_date,
            order__created_at__lte=end_date,
            order__status__in=['completed', 'processing']
        ).select_related('product')
        
        # 按产品统计销售量
        product_sales = {}
        for item in order_items:
            product = item.product
            if product.id not in product_sales:
                product_sales[product.id] = {
                    'id': product.id,
                    'name': product.name,
                    'image': product.image.url if product.image else None,
                    'price': product.price,
                    'quantity_sold': 0,
                    'total_sales': 0
                }
            
            product_sales[product.id]['quantity_sold'] += item.quantity
            product_sales[product.id]['total_sales'] += item.price * item.quantity
        
        # 转换为列表并排序
        result = list(product_sales.values())
        result.sort(key=lambda x: x['quantity_sold'], reverse=True)
        
        return result[:limit]
    
    @staticmethod
    def get_user_acquisition(days=30, interval='day'):
        """获取用户增长趋势
        
        Args:
            days: 统计天数，默认30天
            interval: 时间间隔，可选 'day', 'week', 'month'
            
        Returns:
            list: 包含日期和新用户数的列表
        """
        end_date = timezone.now()
        start_date = end_date - timedelta(days=days)
        
        # 获取时间范围内注册的用户
        profiles = Profile.objects.filter(
            created_at__gte=start_date,
            created_at__lte=end_date
        )
        
        # 按日期分组统计新用户
        users_by_date = {}
        for profile in profiles:
            date_key = None
            if interval == 'day':
                date_key = profile.created_at.date()
            elif interval == 'week':
                date_key = profile.created_at.date() - timedelta(days=profile.created_at.weekday())
            elif interval == 'month':
                date_key = profile.created_at.date().replace(day=1)
            
            if date_key not in users_by_date:
                users_by_date[date_key] = 0
            
            users_by_date[date_key] += 1
        
        # 生成完整的日期范围
        date_range = []
        current_date = start_date.date()
        while current_date <= end_date.date():
            date_key = None
            if interval == 'day':
                date_key = current_date
                step = timedelta(days=1)
            elif interval == 'week':
                date_key = current_date - timedelta(days=current_date.weekday())
                step = timedelta(days=7)
            elif interval == 'month':
                date_key = current_date.replace(day=1)
                # 移动到下个月
                if current_date.month == 12:
                    next_month = current_date.replace(year=current_date.year + 1, month=1, day=1)
                else:
                    next_month = current_date.replace(month=current_date.month + 1, day=1)
                step = next_month - current_date
            
            if date_key not in users_by_date:
                users_by_date[date_key] = 0
            
            current_date += step
        
        # 转换为列表并排序
        result = [
            {
                'date': date.strftime('%Y-%m-%d'),
                'new_users': count
            }
            for date, count in users_by_date.items()
        ]
        
        result.sort(key=lambda x: x['date'])
        
        return result
    
    @staticmethod
    def get_inventory_status():
        """获取库存状态数据
        
        Returns:
            dict: 包含库存状态统计和低库存商品列表
        """
        # 获取所有商品
        products = Product.objects.all()
        
        # 统计库存状态
        total_products = products.count()
        low_stock_threshold = 10  # 低库存阈值
        out_of_stock = products.filter(stock=0).count()
        low_stock = products.filter(stock__gt=0, stock__lte=low_stock_threshold).count()
        healthy_stock = products.filter(stock__gt=low_stock_threshold).count()
        
        # 获取低库存商品
        low_stock_products = products.filter(
            Q(stock=0) | Q(stock__gt=0, stock__lte=low_stock_threshold)
        ).order_by('stock')[:10]  # 只返回前10个
        
        low_stock_list = []
        for product in low_stock_products:
            status = 'out_of_stock' if product.stock == 0 else 'low_stock'
            low_stock_list.append({
                'id': product.id,
                'name': product.name,
                'stock': product.stock,
                'status': status
            })
        
        # 计算库存风险
        # inventory_risk = []
        # for prediction in sales_predictions:
        #     product = prediction.product
        #     days_of_stock = product.stock / prediction.predicted_sales if prediction.predicted_sales > 0 else float('inf')
        #     
        #     risk_level = 'high' if days_of_stock < 7 else ('medium' if days_of_stock < 14 else 'low')
        #     
        #     inventory_risk.append({
        #         'id': product.id,
        #         'name': product.name,
        #         'current_stock': product.stock,
        #         'predicted_sales': prediction.predicted_sales,
        #         'days_of_stock': round(days_of_stock, 1),
        #         'risk_level': risk_level
        #     })
        # 
        # # 按风险等级排序
        # inventory_risk.sort(key=lambda x: x['days_of_stock'])
        
        return {
            'total_products': total_products,
            'out_of_stock': out_of_stock,
            'low_stock': low_stock,
            'healthy_stock': healthy_stock,
            'low_stock_percentage': (out_of_stock + low_stock) / total_products * 100 if total_products > 0 else 0,
            'low_stock_products': low_stock_list,
            # 'inventory_risk': inventory_risk[:10]  # 只返回前10个高风险商品
        }
    
    @staticmethod
    def get_order_status_summary():
        """获取订单状态摘要
        
        Returns:
            dict: 包含各状态订单数量和比例
        """
        # 获取所有订单
        orders = Order.objects.all()
        
        # 统计各状态订单数量
        total_orders = orders.count()
        pending = orders.filter(status='pending').count()
        processing = orders.filter(status='processing').count()
        shipped = orders.filter(status='shipped').count()
        delivered = orders.filter(status='delivered').count()
        cancelled = orders.filter(status='cancelled').count()
        
        return {
            'total_orders': total_orders,
            'pending': {
                'count': pending,
                'percentage': pending / total_orders * 100 if total_orders > 0 else 0
            },
            'processing': {
                'count': processing,
                'percentage': processing / total_orders * 100 if total_orders > 0 else 0
            },
            'shipped': {
                'count': shipped,
                'percentage': shipped / total_orders * 100 if total_orders > 0 else 0
            },
            'delivered': {
                'count': delivered,
                'percentage': delivered / total_orders * 100 if total_orders > 0 else 0
            },
            'cancelled': {
                'count': cancelled,
                'percentage': cancelled / total_orders * 100 if total_orders > 0 else 0
            }
        }
    
    @staticmethod
    def get_customer_insights():
        """获取客户洞察数据
        
        Returns:
            dict: 包含客户活跃度、复购率等信息
        """
        # 获取所有订单
        orders = Order.objects.all().select_related('user')
        
        # 统计用户订单数量
        user_orders = {}
        for order in orders:
            user_id = order.user.id
            if user_id not in user_orders:
                user_orders[user_id] = []
            
            user_orders[user_id].append(order)
        
        # 计算用户数量和平均订单数
        total_users = len(user_orders)
        total_orders = sum(len(orders) for orders in user_orders.values())
        avg_orders_per_user = total_orders / total_users if total_users > 0 else 0
        
        # 计算复购率（下过多于1个订单的用户比例）
        repeat_customers = sum(1 for user_id, orders in user_orders.items() if len(orders) > 1)
        repeat_purchase_rate = repeat_customers / total_users * 100 if total_users > 0 else 0
        
        # 计算客户价值分布
        customer_value = {}
        for user_id, user_order_list in user_orders.items():
            total_spent = sum(order.total_amount for order in user_order_list)
            customer_value[user_id] = total_spent
        
        # 将客户按价值分组
        value_distribution = {
            'low': 0,      # 0-50
            'medium': 0,   # 50-200
            'high': 0,     # 200+
        }
        
        for value in customer_value.values():
            if value < 50:
                value_distribution['low'] += 1
            elif value < 200:
                value_distribution['medium'] += 1
            else:
                value_distribution['high'] += 1
        
        # 计算各组比例
        for key in value_distribution:
            value_distribution[key] = {
                'count': value_distribution[key],
                'percentage': value_distribution[key] / total_users * 100 if total_users > 0 else 0
            }
        
        # 计算最近30天的活跃用户
        thirty_days_ago = timezone.now() - timedelta(days=30)
        active_users = len(set(order.user.id for order in orders if order.created_at >= thirty_days_ago))
        
        return {
            'total_users': total_users,
            'active_users': active_users,
            'activity_rate': active_users / total_users * 100 if total_users > 0 else 0,
            'avg_orders_per_user': avg_orders_per_user,
            'repeat_purchase_rate': repeat_purchase_rate,
            'customer_value_distribution': value_distribution
        } 