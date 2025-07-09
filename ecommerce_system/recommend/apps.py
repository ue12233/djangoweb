from django.apps import AppConfig


class RecommendConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'recommend'
    verbose_name = '智能推荐系统'
    
    def ready(self):
        # 导入信号处理器
        import recommend.signals 