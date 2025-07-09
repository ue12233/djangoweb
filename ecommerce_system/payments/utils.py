import os
import logging
from django.conf import settings
from alipay import AliPay, AliPayConfig
from datetime import datetime
import json
import urllib.parse

logger = logging.getLogger(__name__)

class AlipayAPI:
    """支付宝支付接口封装类"""
    
    def __init__(self):
        """初始化支付宝API客户端"""
        try:
            # 初始化支付宝客户端
            self.alipay = AliPay(
                appid=settings.ALIPAY_APPID,
                app_notify_url=settings.ALIPAY_NOTIFY_URL,  # 默认异步回调 url
                app_private_key_string=settings.ALIPAY_APP_PRIVATE_KEY_STRING,
                alipay_public_key_string=settings.ALIPAY_PUBLIC_KEY_STRING,
                sign_type=settings.ALIPAY_SIGN_TYPE,
                debug=settings.DEBUG,  # 沙箱模式
                verbose=False,  # 输出调试数据
                config=AliPayConfig(timeout=15)  # 可选，请求超时时间
            )
            logger.info("支付宝客户端初始化成功")
        except Exception as e:
            logger.error(f"支付宝客户端初始化失败: {str(e)}")
            raise
    
    def create_pay_url(self, out_trade_no, total_amount, subject, body=None, return_url=None):
        """
        创建支付链接，支持PC端和移动端支付
        
        Args:
            out_trade_no (str): 商户订单号
            total_amount (float): 订单总金额
            subject (str): 订单标题
            body (str, optional): 订单描述
            return_url (str, optional): 支付完成后的同步回调地址，默认使用settings中的配置
            
        Returns:
            tuple: (web_pay_url, wap_pay_url, app_pay_info) - PC端支付链接、移动端支付链接、APP唤起信息
        """
        if not self.alipay:
            logger.error('支付宝客户端未初始化')
            return None, None, None
            
        try:
            # 使用传入的return_url或默认配置
            return_url = return_url or settings.ALIPAY_RETURN_URL
            
            # 确保金额格式正确
            total_amount = str(round(float(total_amount), 2))
            
            # 构建订单参数
            order_params = {
                'out_trade_no': out_trade_no,
                'total_amount': total_amount,
                'subject': subject,
                'product_code': 'FAST_INSTANT_TRADE_PAY'  # 电脑网站支付
            }
            
            if body:
                order_params['body'] = body
            
            # 支付网关
            gateway = 'https://openapi.alipaydev.com/gateway.do' if settings.ALIPAY_DEBUG else 'https://openapi.alipay.com/gateway.do'
            
            # 记录请求参数
            logger.info(f'创建支付链接参数: {order_params}')
            
            # PC端支付 - 生成标准网页支付链接
            web_pay_params = self.alipay.api_alipay_trade_page_pay(
                out_trade_no=order_params['out_trade_no'],
                total_amount=order_params['total_amount'],
                subject=order_params['subject'],
                body=order_params.get('body', ''),
                return_url=return_url,
                notify_url=settings.ALIPAY_NOTIFY_URL
            )
            
            # 记录生成的参数
            logger.info(f'生成的支付参数: {web_pay_params}')
            
            # 构建完整URL
            web_pay_url = f'{gateway}?{web_pay_params}'
            
            # 移动端支付 - 生成WAP支付链接
            wap_pay_params = self.alipay.api_alipay_trade_wap_pay(
                out_trade_no=order_params['out_trade_no'],
                total_amount=order_params['total_amount'],
                subject=order_params['subject'],
                body=order_params.get('body', ''),
                return_url=return_url,
                notify_url=settings.ALIPAY_NOTIFY_URL
            )
            wap_pay_url = f'{gateway}?{wap_pay_params}'
            
            # 构造唤起支付宝APP的URL Scheme
            app_pay_info = {
                'app_pay_url': f'alipays://platformapi/startapp?appId=20000067&url={wap_pay_url}'
            }
            
            logger.info(f'创建支付链接成功: {out_trade_no}')
            return web_pay_url, wap_pay_url, app_pay_info
            
        except Exception as e:
            logger.error(f'创建支付链接失败: {str(e)}')
            return None, None, None
    
    def query_order(self, out_trade_no=None, trade_no=None):
        """
        查询订单状态
        
        Args:
            out_trade_no (str, optional): 商户订单号
            trade_no (str, optional): 支付宝交易号
            
        Returns:
            dict: 查询结果，包含以下字段：
                - trade_no: 支付宝交易号
                - out_trade_no: 商户订单号
                - trade_status: 交易状态
                - total_amount: 订单金额
                - buyer_id: 买家支付宝ID
                - gmt_payment: 支付时间
                - code: 接口调用状态码
                - msg: 接口调用状态描述
        """
        if not self.alipay:
            logger.error('支付宝客户端未初始化')
            return {'code': 'FAIL', 'msg': '支付宝客户端未初始化'}
            
        if not out_trade_no and not trade_no:
            logger.error('商户订单号和支付宝交易号不能同时为空')
            return {'code': 'FAIL', 'msg': '商户订单号和支付宝交易号不能同时为空'}
            
        try:
            # 查询订单
            result = self.alipay.api_alipay_trade_query(
                out_trade_no=out_trade_no,
                trade_no=trade_no
            )
            
            if result.get('code') == '10000':  # 接口调用成功
                logger.info(f'查询订单成功: {out_trade_no or trade_no}')
                return {
                    'code': 'SUCCESS',
                    'trade_no': result.get('trade_no'),
                    'out_trade_no': result.get('out_trade_no'),
                    'trade_status': result.get('trade_status'),
                    'total_amount': float(result.get('total_amount', 0)),
                    'buyer_id': result.get('buyer_user_id'),
                    'gmt_payment': result.get('send_pay_date'),
                    'msg': '查询成功'
                }
            else:
                logger.warning(f'查询订单失败: {result.get("sub_code")} - {result.get("sub_msg")}')
                return {
                    'code': 'FAIL',
                    'msg': f'查询失败: {result.get("sub_msg")}'
                }
                
        except Exception as e:
            logger.error(f'查询订单异常: {str(e)}')
            return {'code': 'FAIL', 'msg': f'查询异常: {str(e)}'}
    
    def refund_order(self, out_trade_no, refund_amount, refund_reason=None, out_request_no=None):
        """
        申请退款
        
        Args:
            out_trade_no (str): 商户订单号
            refund_amount (float): 退款金额
            refund_reason (str, optional): 退款原因
            out_request_no (str, optional): 退款请求号，不传则使用时间戳生成
            
        Returns:
            dict: 退款结果，包含以下字段：
                - code: 退款状态码
                - msg: 退款状态描述
                - trade_no: 支付宝交易号
                - out_trade_no: 商户订单号
                - refund_amount: 退款金额
                - gmt_refund: 退款时间
        """
        if not self.alipay:
            logger.error('支付宝客户端未初始化')
            return {'code': 'FAIL', 'msg': '支付宝客户端未初始化'}
            
        try:
            # 如果没有提供退款请求号，使用时间戳生成
            if not out_request_no:
                out_request_no = f"refund_{out_trade_no}_{int(datetime.now().timestamp())}"
            
            # 发起退款请求
            result = self.alipay.api_alipay_trade_refund(
                out_trade_no=out_trade_no,
                refund_amount=str(refund_amount),
                refund_reason=refund_reason,
                out_request_no=out_request_no
            )
            
            if result.get('code') == '10000':  # 退款成功
                logger.info(f'退款成功: {out_trade_no}, 退款金额: {refund_amount}')
                return {
                    'code': 'SUCCESS',
                    'msg': '退款成功',
                    'trade_no': result.get('trade_no'),
                    'out_trade_no': result.get('out_trade_no'),
                    'refund_amount': float(result.get('refund_amount', 0)),
                    'gmt_refund': result.get('gmt_refund'),
                    'out_request_no': out_request_no
                }
            else:
                logger.warning(f'退款失败: {result.get("sub_code")} - {result.get("sub_msg")}')
                return {
                    'code': 'FAIL',
                    'msg': f'退款失败: {result.get("sub_msg")}'
                }
                
        except Exception as e:
            logger.error(f'退款异常: {str(e)}')
            return {'code': 'FAIL', 'msg': f'退款异常: {str(e)}'}
    
    def query_refund(self, out_trade_no, out_request_no):
        """
        查询退款状态
        
        Args:
            out_trade_no (str): 商户订单号
            out_request_no (str): 退款请求号
            
        Returns:
            dict: 退款查询结果，包含以下字段：
                - code: 查询状态码
                - msg: 查询状态描述
                - trade_no: 支付宝交易号
                - out_trade_no: 商户订单号
                - out_request_no: 退款请求号
                - refund_amount: 退款金额
                - refund_status: 退款状态
        """
        if not self.alipay:
            logger.error('支付宝客户端未初始化')
            return {'code': 'FAIL', 'msg': '支付宝客户端未初始化'}
            
        try:
            # 查询退款状态
            result = self.alipay.api_alipay_trade_fastpay_refund_query(
                out_trade_no=out_trade_no,
                out_request_no=out_request_no
            )
            
            if result.get('code') == '10000':  # 查询成功
                logger.info(f'查询退款成功: {out_trade_no}, 退款请求号: {out_request_no}')
                return {
                    'code': 'SUCCESS',
                    'msg': '查询成功',
                    'trade_no': result.get('trade_no'),
                    'out_trade_no': result.get('out_trade_no'),
                    'out_request_no': result.get('out_request_no'),
                    'refund_amount': float(result.get('refund_amount', 0)),
                    'refund_status': result.get('refund_status')
                }
            else:
                logger.warning(f'查询退款失败: {result.get("sub_code")} - {result.get("sub_msg")}')
                return {
                    'code': 'FAIL',
                    'msg': f'查询失败: {result.get("sub_msg")}'
                }
                
        except Exception as e:
            logger.error(f'查询退款异常: {str(e)}')
            return {'code': 'FAIL', 'msg': f'查询异常: {str(e)}'}
    
    def verify_async_notification(self, data):
        """
        验证异步通知的真实性
        
        Args:
            data (dict): 支付宝异步通知的数据
            
        Returns:
            tuple: (bool, dict) - (验证是否通过, 处理后的数据)
        """
        if not self.alipay:
            logger.error('支付宝客户端未初始化')
            return False, None
            
        try:
            # 验证签名
            signature = data.pop('sign', None)
            if not signature:
                logger.error('异步通知数据缺少签名')
                return False, None
                
            # 验证签名
            is_valid = self.alipay.verify(data, signature)
            if not is_valid:
                logger.error('异步通知签名验证失败')
                return False, None
                
            # 验证app_id
            if data.get('app_id') != settings.ALIPAY_APPID:
                logger.error('异步通知app_id不匹配')
                return False, None
                
            # 验证交易状态
            trade_status = data.get('trade_status')
            if trade_status not in ['TRADE_SUCCESS', 'TRADE_FINISHED']:
                logger.warning(f'异步通知交易状态异常: {trade_status}')
                return False, None
                
            logger.info(f'异步通知验证通过: {data.get("out_trade_no")}')
            return True, data
            
        except Exception as e:
            logger.error(f'验证异步通知失败: {str(e)}')
            return False, None

    def create_payment(self, subject, total_amount, out_trade_no, return_url):
        """
        创建支付宝支付链接
        """
        try:
            # 生成支付链接
            order_string = self.alipay.api_alipay_trade_page_pay(
                out_trade_no=out_trade_no,  # 商户订单号
                total_amount=total_amount,  # 支付金额
                subject=subject,  # 订单标题
                return_url=return_url,  # 同步回调地址
                notify_url=settings.ALIPAY_NOTIFY_URL  # 异步通知地址
            )
            
            # 生成完整的支付链接
            pay_url = f"{settings.ALIPAY_GATEWAY}?{order_string}"
            logger.info(f"生成支付链接成功: {pay_url}")
            return pay_url
            
        except Exception as e:
            logger.error(f"生成支付链接失败: {str(e)}")
            raise 