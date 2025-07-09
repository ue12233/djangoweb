from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    # 支付相关
    path('create/<int:order_id>/', views.create_payment, name='create_payment'),
    path('alipay/return/', views.alipay_return, name='payment_return'),
    path('alipay/notify/', views.alipay_notify, name='payment_notify'),
    path('status/<int:payment_id>/', views.payment_status, name='payment_status'),
    
    # API接口 - 检查支付状态
    path('check-status/<int:payment_id>/', views.check_payment_status, name='check_payment_status'),
    
    # 支付成功页面
    path('success/<str:order_id>/', views.payment_success, name='payment_success'),
] 