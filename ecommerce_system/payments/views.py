import json
import uuid
import logging
from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET
from django.contrib.auth.decorators import login_required
from django.urls import reverse
from django.utils import timezone
from django.conf import settings
from django.contrib import messages
import time

from products.models import Order  # 从 products 应用导入 Order 模型
from .models import Payment
from .utils import AlipayAPI

logger = logging.getLogger(__name__)

@login_required
def create_payment(request, order_id):
    """创建支付"""
    try:
        # 获取订单信息
        order = Order.objects.get(id=order_id, user=request.user)
        
        # 检查订单状态
        if order.status != 'pending':
            messages.error(request, "订单状态不正确")
            return redirect('orders:order_detail', order_id=order_id)
            
        # 生成商户订单号
        out_trade_no = f"ORDER_{order.id}_{int(time.time())}"
    
        # 创建支付记录
        payment = Payment.objects.create(
            order_id=str(order.id),
            user=request.user,
            amount=order.total_amount,
            payment_method=Payment.PAYMENT_METHOD_ALIPAY,
            out_trade_no=out_trade_no,
            status=Payment.STATUS_PENDING
        )
    
        # 获取支付宝API实例
        alipay_api = AlipayAPI()
    
        # 生成支付链接
        return_url = request.build_absolute_uri(reverse('payments:payment_return'))
        pay_url = alipay_api.create_payment(
            subject=f"订单 {order.order_number}",
            total_amount=str(order.total_amount),
            out_trade_no=out_trade_no,
            return_url=return_url
        )
        
        # 更新支付记录
        payment.payment_url = pay_url
        payment.save()
        
        # 记录日志
        logger.info(f"创建支付成功 - 订单ID: {order.id}, 支付ID: {payment.id}")
        
        # 返回支付页面
        return render(request, 'payments/payment_page.html', {
            'payment': payment,
            'pay_url': pay_url,
            'order_id': order.id
        })
        
    except Order.DoesNotExist:
        messages.error(request, "订单不存在")
        return redirect('orders:order_list')
    except Exception as e:
        logger.error(f"创建支付失败: {str(e)}")
        messages.error(request, "创建支付失败，请稍后重试")
        return redirect('orders:order_detail', order_id=order_id)

@login_required
def payment_status(request, payment_id):
    """
    查看支付状态
    
    Args:
        request: HTTP请求对象
        payment_id: 支付记录ID
        
    Returns:
        支付状态页面
    """
    payment = get_object_or_404(Payment, id=payment_id, user=request.user)
    
    # 如果支付记录是待支付状态，查询最新支付状态
    if payment.status == Payment.STATUS_PENDING:
        alipay_api = AlipayAPI()
        result = alipay_api.query_order(out_trade_no=payment.out_trade_no)
        
        if result and result.get('trade_status') == 'TRADE_SUCCESS':
            # 支付成功，更新支付记录
            payment.mark_as_paid(
                trade_no=result.get('trade_no'),
                paid_at=result.get('gmt_payment'),
                response=result
            )
    
    return render(request, 'payments/payment_status.html', {'payment': payment})

@csrf_exempt
@require_POST
def alipay_notify(request):
    """
    支付宝异步通知接口
    
    Args:
        request: HTTP请求对象
        
    Returns:
        HTTP响应
    """
    data = request.POST.dict()
    logger.info(f"收到支付宝异步通知: {data}")
    
    # 初始化支付宝API
    alipay_api = AlipayAPI()
    
    # 验证通知的真实性
    if alipay_api.verify_async_notification(data):
        out_trade_no = data.get('out_trade_no')
        trade_status = data.get('trade_status')
        trade_no = data.get('trade_no')
        
        try:
            payment = Payment.objects.get(out_trade_no=out_trade_no)
            
            # 根据交易状态更新支付记录
            if trade_status == 'TRADE_SUCCESS' or trade_status == 'TRADE_FINISHED':
                if payment.status != Payment.STATUS_SUCCESS:
                    payment.mark_as_paid(
                        trade_no=trade_no,
                        paid_at=timezone.now(),
                        response=data
                    )
                    logger.info(f"支付成功: {out_trade_no}")
            elif trade_status == 'TRADE_CLOSED':
                payment.status = Payment.STATUS_CLOSED
                payment.save()
                logger.info(f"交易关闭: {out_trade_no}")
            
            return HttpResponse('success')
        except Payment.DoesNotExist:
            logger.error(f"找不到对应的支付记录: {out_trade_no}")
            return HttpResponse('fail')
    else:
        logger.error("支付宝异步通知验证失败")
        return HttpResponse('fail')

@require_GET
def alipay_return(request):
    """
    支付宝同步跳转接口
    
    Args:
        request: HTTP请求对象
        
    Returns:
        重定向到支付状态页面
    """
    data = request.GET.dict()
    logger.info(f"支付宝同步跳转: {data}")
    
    out_trade_no = data.get('out_trade_no')
    
    try:
        payment = Payment.objects.get(out_trade_no=out_trade_no)
        
        # 查询支付状态
        alipay_api = AlipayAPI()
        result = alipay_api.query_order(out_trade_no=out_trade_no)
        
        if result and result.get('trade_status') == 'TRADE_SUCCESS':
            # 更新支付状态
            payment.mark_as_paid(
                trade_no=result.get('trade_no'),
                paid_at=result.get('gmt_payment'),
                response=result
            )
        
        # 重定向到支付状态页面
        return redirect('payments:payment_status', payment_id=payment.id)
    except Payment.DoesNotExist:
        logger.error(f"找不到对应的支付记录: {out_trade_no}")
        return render(request, 'payments/payment_error.html', {
            'error_message': '找不到对应的支付记录'
        })

@login_required
def check_payment_status(request, payment_id):
    """查询支付状态API
    
    Args:
        request: HTTP请求对象
        payment_id: 支付记录ID
        
    Returns:
        JSON响应，包含支付状态
    """
    try:
        payment = Payment.objects.get(id=payment_id, user=request.user)
        
        # 如果支付状态是等待支付，则查询支付宝
        if payment.status == Payment.STATUS_PENDING:
            alipay_api = AlipayAPI()
            result = alipay_api.query_order(out_trade_no=payment.out_trade_no)
            
            if result and result.get('trade_status') == 'TRADE_SUCCESS':
                # 更新支付状态
                payment.mark_as_paid(
                    trade_no=result.get('trade_no'),
                    paid_at=result.get('gmt_payment'),
                    response=result
                )
                return JsonResponse({'status': 'success'})
        
        # 返回当前状态
        return JsonResponse({'status': payment.status})
    except Payment.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': '找不到支付记录'}, status=404)
    except Exception as e:
        logger.error(f"检查支付状态出错: {str(e)}")
        return JsonResponse({'status': 'error', 'message': '检查支付状态失败'}, status=500)

@login_required
def payment_success(request, order_id):
    """支付成功页面
    
    Args:
        request: HTTP请求对象
        order_id: 订单ID
        
    Returns:
        支付成功页面
    """
    # 获取支付记录
    try:
        payment = Payment.objects.filter(order_id=order_id, user=request.user).latest('created_at')
        
        # 如果支付未成功，重定向到订单详情页
        if payment.status != Payment.STATUS_SUCCESS:
            messages.info(request, '支付尚未完成，请继续完成支付')
            return redirect('products:order_detail', order_id=order_id)
            
        return render(request, 'payments/payment_success.html', {
            'payment': payment,
            'order_id': order_id
        })
    except Payment.DoesNotExist:
        messages.error(request, '找不到相关支付记录')
        return redirect('products:order_detail', order_id=order_id)
