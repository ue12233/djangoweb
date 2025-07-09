from django.contrib import admin
from .models import Payment

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('out_trade_no', 'order_id', 'user', 'amount', 'payment_method', 'status', 'created_at', 'paid_at')
    list_filter = ('status', 'payment_method', 'created_at')
    search_fields = ('out_trade_no', 'order_id', 'user__username', 'trade_no')
    readonly_fields = ('out_trade_no', 'trade_no', 'created_at', 'updated_at', 'paid_at', 'raw_response')
    date_hierarchy = 'created_at'
    ordering = ('-created_at',)
    
    fieldsets = (
        ('基本信息', {
            'fields': ('user', 'order_id', 'amount', 'status', 'payment_method')
        }),
        ('支付宝信息', {
            'fields': ('out_trade_no', 'trade_no')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at', 'paid_at')
        }),
        ('其他信息', {
            'fields': ('remark', 'raw_response'),
            'classes': ('collapse',)
        })
    )
