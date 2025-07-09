"""
商品推荐机器学习引擎

实现多种推荐算法，用于首页商品推荐
"""

import numpy as np
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from django.db.models import Count, Sum, Avg, F
from django.contrib.auth.models import User
from products.models import Product, Category
from .models import UserBehavior, ProductSimilarity, UserRecommendation, RecommendationBatch
from django.utils import timezone
import logging

logger = logging.getLogger(__name__)

# 行为权重配置
BEHAVIOR_WEIGHTS = {
    'view': 1.0,      # 浏览权重
    'search': 2.0,    # 搜索权重
    'cart': 3.0,      # 加入购物车权重
    'purchase': 5.0,  # 购买权重
    'rate': 4.0,      # 评分权重
}


class RecommendationEngine:
    """推荐引擎基类，提供通用方法"""
    
    def __init__(self):
        self.batch = None
    
    def start_batch(self, algorithm):
        """开始一个新的推荐批次"""
        self.batch = RecommendationBatch.objects.create(algorithm=algorithm)
        return self.batch
    
    def end_batch(self, successful=True, error_message=None, recommendations_count=0):
        """结束当前批次"""
        if self.batch:
            self.batch.completed_at = timezone.now()
            self.batch.successful = successful
            self.batch.error_message = error_message
            self.batch.recommendations_count = recommendations_count
            self.batch.save()
    
    def get_user_item_matrix(self):
        """构建用户-商品交互矩阵"""
        # 获取所有用户行为
        behaviors = UserBehavior.objects.all()
        
        # 将行为转换为DataFrame
        data = []
        for behavior in behaviors:
            weight = BEHAVIOR_WEIGHTS.get(behavior.action_type, 1.0)
            score = behavior.score * weight
            data.append({
                'user_id': behavior.user_id,
                'product_id': behavior.product_id,
                'score': score
            })
        
        if not data:
            return pd.DataFrame()
        
        # 创建DataFrame
        df = pd.DataFrame(data)
        
        # 聚合每个用户对每个商品的总分
        matrix = df.groupby(['user_id', 'product_id'])['score'].sum().reset_index()
        
        # 透视为用户-商品矩阵
        user_item_matrix = matrix.pivot(
            index='user_id', 
            columns='product_id', 
            values='score'
        ).fillna(0)
        
        return user_item_matrix
    
    def calculate_product_similarity(self):
        """计算商品之间的相似度"""
        # 获取用户-商品矩阵
        user_item_matrix = self.get_user_item_matrix()
        
        if user_item_matrix.empty:
            logger.warning("用户-商品矩阵为空，无法计算商品相似度")
            return
        
        # 转置为商品-用户矩阵
        item_user_matrix = user_item_matrix.T
        
        # 计算余弦相似度
        similarity = cosine_similarity(item_user_matrix)
        
        # 创建商品相似度DataFrame
        product_ids = item_user_matrix.index.tolist()
        similarity_df = pd.DataFrame(
            similarity, 
            index=product_ids, 
            columns=product_ids
        )
        
        # 存储到数据库
        batch_objects = []
        for product_a_id in product_ids:
            for product_b_id in product_ids:
                if product_a_id != product_b_id:
                    sim_score = similarity_df.loc[product_a_id, product_b_id]
                    batch_objects.append(
                        ProductSimilarity(
                            product_a_id=product_a_id,
                            product_b_id=product_b_id,
                            similarity_score=sim_score
                        )
                    )
                    
                    # 批量创建，避免内存问题
                    if len(batch_objects) >= 1000:
                        ProductSimilarity.objects.bulk_create(
                            batch_objects, 
                            update_conflicts=True,
                            unique_fields=['product_a', 'product_b'],
                            update_fields=['similarity_score', 'updated_at']
                        )
                        batch_objects = []
        
        # 处理剩余的对象
        if batch_objects:
            ProductSimilarity.objects.bulk_create(
                batch_objects,
                update_conflicts=True,
                unique_fields=['product_a', 'product_b'],
                update_fields=['similarity_score', 'updated_at']
            )
        
        logger.info(f"已计算并存储 {len(product_ids)} 个商品间的相似度")


class CollaborativeFilteringRecommender(RecommendationEngine):
    """协同过滤推荐器"""
    
    def recommend_for_user(self, user_id, limit=20):
        """为指定用户生成推荐商品"""
        try:
            # 获取用户已交互的商品
            interacted_products = UserBehavior.objects.filter(
                user_id=user_id
            ).values_list('product_id', flat=True).distinct()
            
            # 如果用户没有任何交互，返回热门商品
            if not interacted_products:
                popular_recommender = PopularityRecommender()
                return popular_recommender.get_popular_products(limit)
            
            # 获取与用户交互过的商品相似的其他商品
            similar_products = ProductSimilarity.objects.filter(
                product_a__in=interacted_products
            ).exclude(
                product_b__in=interacted_products  # 排除用户已交互的商品
            ).order_by('-similarity_score')
            
            # 聚合并计算推荐分数
            recommendations = {}
            for sim in similar_products:
                product_id = sim.product_b_id
                if product_id in recommendations:
                    recommendations[product_id] += sim.similarity_score
                else:
                    recommendations[product_id] = sim.similarity_score
            
            # 排序并限制数量
            sorted_recommendations = sorted(
                recommendations.items(), 
                key=lambda x: x[1], 
                reverse=True
            )[:limit]
            
            # 获取推荐商品详情
            recommended_products = []
            for product_id, score in sorted_recommendations:
                try:
                    product = Product.objects.get(id=product_id)
                    recommended_products.append({
                        'product': product,
                        'score': score,
                        'reason': '基于您的浏览历史推荐'
                    })
                except Product.DoesNotExist:
                    continue
            
            # 存储推荐结果
            batch_objects = []
            for rec in recommended_products:
                batch_objects.append(
                    UserRecommendation(
                        user_id=user_id,
                        product=rec['product'],
                        score=rec['score'],
                        reason=rec['reason']
                    )
                )
            
            if batch_objects:
                UserRecommendation.objects.filter(user_id=user_id).delete()
                UserRecommendation.objects.bulk_create(batch_objects)
            
            return recommended_products
            
        except Exception as e:
            logger.error(f"为用户 {user_id} 生成推荐时出错: {str(e)}")
            return []
    
    def run_batch_recommendations(self):
        """为所有用户生成推荐"""
        try:
            batch = self.start_batch('collaborative')
            
            # 计算商品相似度
            self.calculate_product_similarity()
            
            # 为每个用户生成推荐
            users = User.objects.all()
            recommendations_count = 0
            
            for user in users:
                user_recommendations = self.recommend_for_user(user.id, limit=50)
                recommendations_count += len(user_recommendations)
            
            self.end_batch(
                successful=True,
                recommendations_count=recommendations_count
            )
            
            logger.info(f"协同过滤批处理完成: {recommendations_count} 条推荐")
            return True
            
        except Exception as e:
            logger.error(f"协同过滤批处理出错: {str(e)}")
            self.end_batch(successful=False, error_message=str(e))
            return False


class ContentBasedRecommender(RecommendationEngine):
    """基于内容的推荐器"""
    
    def recommend_for_user(self, user_id, limit=20):
        """基于用户喜欢的商品类别和特征推荐商品"""
        try:
            # 获取用户最常交互的商品类别
            user_categories = UserBehavior.objects.filter(
                user_id=user_id
            ).values(
                'product__category'
            ).annotate(
                interaction_score=Sum('score')
            ).order_by('-interaction_score')[:5]
            
            category_ids = [cat['product__category'] for cat in user_categories]
            
            # 如果没有类别数据，返回热门商品
            if not category_ids:
                popular_recommender = PopularityRecommender()
                return popular_recommender.get_popular_products(limit)
            
            # 获取用户已交互的商品
            interacted_products = UserBehavior.objects.filter(
                user_id=user_id
            ).values_list('product_id', flat=True).distinct()
            
            # 从用户喜欢的类别中找出未交互过的高评分商品
            recommended_products = []
            for category_id in category_ids:
                category_products = Product.objects.filter(
                    category_id=category_id,
                    is_active=True
                ).exclude(
                    id__in=interacted_products
                ).annotate(
                    avg_rating=Avg('reviews__rating')
                ).order_by('-avg_rating', '-created_at')[:10]
                
                for product in category_products:
                    # 计算推荐分数 (这里简化处理)
                    score = 0.8  # 基础分
                    if product.avg_rating:
                        score += min(product.avg_rating / 5.0, 0.2)  # 根据评分加分
                    
                    category_name = product.category.name if product.category else "未分类"
                    
                    recommended_products.append({
                        'product': product,
                        'score': score,
                        'reason': f'基于您喜欢的{category_name}类别推荐'
                    })
            
            # 排序并限制数量
            recommended_products.sort(key=lambda x: x['score'], reverse=True)
            recommended_products = recommended_products[:limit]
            
            # 存储推荐结果
            batch_objects = []
            for rec in recommended_products:
                batch_objects.append(
                    UserRecommendation(
                        user_id=user_id,
                        product=rec['product'],
                        score=rec['score'],
                        reason=rec['reason']
                    )
                )
            
            if batch_objects:
                # 更新已有记录
                UserRecommendation.objects.filter(
                    user_id=user_id
                ).delete()
                
                # 批量创建新记录
                UserRecommendation.objects.bulk_create(batch_objects)
            
            return recommended_products
            
        except Exception as e:
            logger.error(f"基于内容为用户 {user_id} 生成推荐时出错: {str(e)}")
            return []


class HybridRecommender(RecommendationEngine):
    """混合推荐器，结合协同过滤和基于内容的推荐"""
    
    def recommend_for_user(self, user_id, limit=20):
        """结合多种推荐方法"""
        try:
            # 初始化推荐器
            cf_recommender = CollaborativeFilteringRecommender()
            cb_recommender = ContentBasedRecommender()
            
            # 获取两种推荐结果
            cf_recs = cf_recommender.recommend_for_user(user_id, limit=limit)
            cb_recs = cb_recommender.recommend_for_user(user_id, limit=limit)
            
            # 合并推荐结果
            all_recs = {}
            
            # 添加协同过滤推荐，权重0.7
            for rec in cf_recs:
                product_id = rec['product'].id
                all_recs[product_id] = {
                    'product': rec['product'],
                    'score': rec['score'] * 0.7,
                    'reason': rec['reason']
                }
            
            # 添加基于内容推荐，权重0.3
            for rec in cb_recs:
                product_id = rec['product'].id
                if product_id in all_recs:
                    # 如果已存在，增加分数并更新原因
                    all_recs[product_id]['score'] += rec['score'] * 0.3
                    all_recs[product_id]['reason'] = '根据您的兴趣和浏览历史推荐'
                else:
                    rec['score'] *= 0.3
                    all_recs[product_id] = rec
            
            # 转换为列表并排序
            recommendations = list(all_recs.values())
            recommendations.sort(key=lambda x: x['score'], reverse=True)
            
            # 限制数量
            recommendations = recommendations[:limit]
            
            # 存储推荐结果
            batch_objects = []
            for rec in recommendations:
                batch_objects.append(
                    UserRecommendation(
                        user_id=user_id,
                        product=rec['product'],
                        score=rec['score'],
                        reason=rec['reason']
                    )
                )
            
            if batch_objects:
                UserRecommendation.objects.filter(user_id=user_id).delete()
                UserRecommendation.objects.bulk_create(batch_objects)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"混合推荐为用户 {user_id} 生成推荐时出错: {str(e)}")
            return []


class PopularityRecommender:
    def get_popular_products(self, limit=20):
        try:
            popular_products = Product.objects.filter(
                is_active=True
            ).order_by('-sales_count')[:limit]
            
            recommendations = []
            for product in popular_products:
                recommendations.append({
                    'product': product,
                    'score': float(product.sales_count or 0),
                    'reason': '热门商品推荐'
                })
            
            return recommendations
            
        except Exception as e:
            logger.error(f"获取热门商品推荐时出错: {str(e)}")
            return []


def get_recommendations_for_user(user_id=None, limit=8):
    """获取用户推荐商品的便捷方法"""
    try:
        # 使用混合推荐系统
        if user_id:
            # 对于已登录用户，使用混合推荐系统
            recommender = HybridRecommender()
            user_recommendations = recommender.recommend_for_user(user_id, limit=limit)
            if user_recommendations:
                return user_recommendations
        
        # 如果用户未登录或没有个性化推荐结果，返回热门商品推荐
        recommender = PopularityRecommender()
        return recommender.get_popular_products(limit=limit)
    except Exception as e:
        logger.error(f"获取推荐时出错: {str(e)}")
        return [] 