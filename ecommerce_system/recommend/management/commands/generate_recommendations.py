from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from recommend.ml_engine import (
    CollaborativeFilteringRecommender, 
    ContentBasedRecommender,
    HybridRecommender,
    PopularityRecommender
)
import time
import logging

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = '生成用户商品推荐'

    def add_arguments(self, parser):
        parser.add_argument(
            '--algorithm',
            type=str,
            choices=['collaborative', 'content', 'hybrid', 'popular'],
            default='hybrid',
            help='指定要使用的推荐算法'
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='强制重新生成所有推荐，忽略缓存'
        )

    def handle(self, *args, **options):
        algorithm = options['algorithm']
        force = options['force']
        
        start_time = time.time()
        self.stdout.write(f"开始生成推荐，使用算法: {algorithm}")
        
        try:
            if algorithm == 'collaborative':
                recommender = CollaborativeFilteringRecommender()
                success = recommender.run_batch_recommendations()
            elif algorithm == 'content':
                recommender = ContentBasedRecommender()
                # TODO: 实现批量内容推荐
                self.stdout.write(self.style.WARNING("内容推荐批处理尚未实现"))
                return
            elif algorithm == 'popular':
                # 热门推荐不需要批处理
                recommender = PopularityRecommender()
                popular_products = recommender.get_popular_products(limit=50)
                success = bool(popular_products)
                self.stdout.write(f"已获取 {len(popular_products)} 个热门商品")
            else:  # hybrid
                # 混合推荐需要依次调用多个推荐器
                cf_recommender = CollaborativeFilteringRecommender()
                cf_success = cf_recommender.run_batch_recommendations()
                
                # 添加更多推荐逻辑...
                success = cf_success
            
            end_time = time.time()
            execution_time = end_time - start_time
            
            if success:
                self.stdout.write(
                    self.style.SUCCESS(f"推荐生成成功! 用时: {execution_time:.2f}秒")
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f"推荐生成部分完成。用时: {execution_time:.2f}秒")
                )
                
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"推荐生成失败: {str(e)}")
            )
            logger.error(f"推荐生成失败: {str(e)}", exc_info=True)
            raise CommandError("推荐生成失败") 