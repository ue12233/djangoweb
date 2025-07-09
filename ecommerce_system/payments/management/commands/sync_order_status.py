from django.core.management.base import BaseCommand
from django.db.models import Q
from products.models import Order
from payments.models import Payment
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = '同步已支付成功的订单状态'

    def add_arguments(self, parser):
        parser.add_argument('--order_id', type=str, help='指定要同步的订单ID')
        
    def handle(self, *args, **options):
        order_id = options.get('order_id')
        
        # 如果指定了订单ID，只同步该订单
        if order_id:
            try:
                order = Order.objects.get(id=order_id)
                self.sync_order(order)
            except Order.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'订单ID={order_id}不存在'))
                return
        else:
            # 同步所有待处理订单的状态
            pending_orders = Order.objects.filter(status='pending')
            self.stdout.write(f'找到{pending_orders.count()}个待处理订单需要同步')
            
            for order in pending_orders:
                self.sync_order(order)
                
        self.stdout.write(self.style.SUCCESS('订单状态同步完成'))
        
    def sync_order(self, order):
        """同步单个订单的状态"""
        try:
            # 查找该订单的最新支付记录
            payment = Payment.objects.filter(
                order_id=str(order.id)
            ).order_by('-created_at').first()
            
            if not payment:
                self.stdout.write(f'订单ID={order.id}没有支付记录，跳过')
                return
                
            if payment.status == Payment.STATUS_SUCCESS and order.status == 'pending':
                # 如果支付成功但订单状态仍为待处理，则更新订单状态为处理中
                old_status = order.status
                order.status = 'processing'
                order.save()
                self.stdout.write(
                    self.style.SUCCESS(
                        f'订单ID={order.id} 状态从"{old_status}"更新为"processing"'
                    )
                )
            else:
                self.stdout.write(
                    f'订单ID={order.id} 支付状态={payment.status} 订单状态={order.status}，无需更新'
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'同步订单ID={order.id}状态时出错: {str(e)}')
            ) 