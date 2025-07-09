from django.db import models
from django.utils import timezone
from django.contrib.auth.models import User

class Payment(models.Model):
    """支付记录模型"""
    
    # 支付状态选项
    STATUS_PENDING = 'pending'
    STATUS_PROCESSING = 'processing'
    STATUS_SUCCESS = 'success'
    STATUS_FAILED = 'failed'
    STATUS_REFUNDED = 'refunded'
    STATUS_CLOSED = 'closed'
    
    STATUS_CHOICES = [
        (STATUS_PENDING, '待支付'),
        (STATUS_PROCESSING, '处理中'),
        (STATUS_SUCCESS, '支付成功'),
        (STATUS_FAILED, '支付失败'),
        (STATUS_REFUNDED, '已退款'),
        (STATUS_CLOSED, '已关闭'),
    ]
    
    # 支付方式选项
    PAYMENT_METHOD_ALIPAY = 'alipay'
    PAYMENT_METHOD_WECHAT = 'wechat'
    PAYMENT_METHOD_BANK = 'bank'
    
    PAYMENT_METHOD_CHOICES = [
        (PAYMENT_METHOD_ALIPAY, '支付宝'),
        (PAYMENT_METHOD_WECHAT, '微信支付'),
        (PAYMENT_METHOD_BANK, '银行转账'),
    ]
    
    # 基本信息字段
    order_id = models.CharField(max_length=32, verbose_name='订单ID')
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    amount = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='支付金额')
    payment_method = models.CharField(
        max_length=20, 
        choices=PAYMENT_METHOD_CHOICES, 
        default=PAYMENT_METHOD_ALIPAY,
        verbose_name='支付方式'
    )
    status = models.CharField(
        max_length=20, 
        choices=STATUS_CHOICES, 
        default=STATUS_PENDING,
        verbose_name='支付状态'
    )
    
    # 支付宝相关字段
    out_trade_no = models.CharField(max_length=64, unique=True, verbose_name='商户订单号')
    trade_no = models.CharField(max_length=64, null=True, blank=True, verbose_name='支付宝交易号')
    
    # 时间记录
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')
    paid_at = models.DateTimeField(null=True, blank=True, verbose_name='支付时间')
    
    # 额外信息
    remark = models.TextField(null=True, blank=True, verbose_name='备注')
    raw_response = models.JSONField(null=True, blank=True, verbose_name='原始响应')
    
    class Meta:
        verbose_name = '支付记录'
        verbose_name_plural = '支付记录'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['out_trade_no']),
            models.Index(fields=['order_id']),
            models.Index(fields=['user']),
            models.Index(fields=['status']),
        ]
    
    def __str__(self):
        return f"支付记录 #{self.out_trade_no}"
    
    def mark_as_paid(self, trade_no=None, paid_at=None, response=None):
        """标记支付成功"""
        self.status = self.STATUS_SUCCESS
        self.paid_at = paid_at or timezone.now()
        
        if trade_no:
            self.trade_no = trade_no
            
        if response:
            self.raw_response = response
            
        self.save()
        
        # 更新订单状态为处理中
        from products.models import Order
        try:
            order = Order.objects.get(id=self.order_id)
            if order.status == 'pending':
                order.status = 'processing'
                order.save()
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.error(f"更新订单状态失败: {str(e)}")
    
    def mark_as_failed(self, reason=None, response=None):
        """标记支付失败"""
        self.status = self.STATUS_FAILED
        
        if reason:
            self.remark = reason
            
        if response:
            self.raw_response = response
            
        self.save()
    
    def mark_as_refunded(self, reason=None, response=None):
        """标记为已退款"""
        self.status = self.STATUS_REFUNDED
        
        if reason:
            self.remark = reason
            
        if response:
            self.raw_response = response
            
        self.save()
        
    def is_paid(self):
        """检查是否已支付成功"""
        return self.status == self.STATUS_SUCCESS
