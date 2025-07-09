import logging
from django.utils.deprecation import MiddlewareMixin
from django.middleware.csrf import get_token

logger = logging.getLogger(__name__)

class AjaxCSRFMiddleware(MiddlewareMixin):
    """
    中间件，用于在响应中添加CSRF令牌，以便AJAX请求能够正确处理CSRF保护
    """
    
    def process_response(self, request, response):
        """
        在响应中添加CSRF令牌
        """
        try:
            # 只处理HTML响应
            content_type = response.get('Content-Type', '')
            if 'text/html' in content_type:
                # 获取CSRF令牌
                csrf_token = get_token(request)
                
                # 检查响应中是否已有CSRF令牌meta标签
                if b'<meta name="csrf-token"' not in response.content:
                    # 在<head>标签后插入CSRF令牌meta标签
                    head_pos = response.content.find(b'</head>')
                    if head_pos > 0:
                        csrf_meta = f'<meta name="csrf-token" content="{csrf_token}">\n'
                        response.content = response.content[:head_pos] + csrf_meta.encode('utf-8') + response.content[head_pos:]
                        logger.debug(f"已添加CSRF令牌meta标签: {csrf_token}")
        except Exception as e:
            logger.error(f"添加CSRF令牌时出错: {str(e)}", exc_info=True)
        
        return response 