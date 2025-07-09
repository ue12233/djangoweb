from django.db import models
from django.contrib.auth.models import User
from products.models import Product
from django.utils import timezone


class UserBehavior(models.Model):
    """用户行为记录，用于机器学习模型训练"""
    
    # 行为类型选项
    ACTION_VIEW = 'view'       # 浏览商品
    ACTION_SEARCH = 'search'   # 搜索
    ACTION_CART = 'cart'       # 加入购物车  
    ACTION_PURCHASE = 'purchase'  # 购买
    ACTION_RATE = 'rate'       # 评分
    ACTION_CHOICES = [
        (ACTION_VIEW, '浏览'),
        (ACTION_SEARCH, '搜索'),
        (ACTION_CART, '加入购物车'),
        (ACTION_PURCHASE, '购买'),
        (ACTION_RATE, '评分'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='behaviors')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='user_behaviors')
    action_type = models.CharField(max_length=20, choices=ACTION_CHOICES)
    score = models.FloatField(default=0.0, help_text='行为权重分数')
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['user', 'action_type']),
            models.Index(fields=['product', 'action_type']),
            models.Index(fields=['timestamp']),
        ]
        
    def __str__(self):
        return f"{self.user.username} {self.get_action_type_display()} {self.product.name}"


class ProductSimilarity(models.Model):
    """商品相似度表，存储预计算的商品相似度"""
    product_a = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='similarities_as_a')
    product_b = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='similarities_as_b')
    similarity_score = models.FloatField(help_text='相似度分数，范围0-1')
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['product_a', 'product_b']
        indexes = [
            models.Index(fields=['product_a', 'similarity_score']),
            models.Index(fields=['product_b', 'similarity_score']),
        ]
    
    def __str__(self):
        return f"{self.product_a.name} - {self.product_b.name}: {self.similarity_score}"


class UserRecommendation(models.Model):
    """用户商品推荐表，存储预计算的推荐结果"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='recommendations')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='recommended_to')
    score = models.FloatField(help_text='推荐分数')
    reason = models.CharField(max_length=100, blank=True, null=True, help_text='推荐原因')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['user', 'product']
        indexes = [
            models.Index(fields=['user', 'score']),
        ]
    
    def __str__(self):
        return f"向 {self.user.username} 推荐 {self.product.name} (分数: {self.score})"


class RecommendationBatch(models.Model):
    """推荐任务批次记录"""
    ALGORITHM_COLLABORATIVE = 'collaborative'  # 协同过滤
    ALGORITHM_CONTENT = 'content'              # 基于内容
    ALGORITHM_HYBRID = 'hybrid'                # 混合推荐
    ALGORITHM_POPULAR = 'popular'              # 热门推荐
    ALGORITHM_CHOICES = [
        (ALGORITHM_COLLABORATIVE, '协同过滤'),
        (ALGORITHM_CONTENT, '基于内容'),
        (ALGORITHM_HYBRID, '混合推荐'),
        (ALGORITHM_POPULAR, '热门推荐'),
    ]
    
    algorithm = models.CharField(max_length=20, choices=ALGORITHM_CHOICES)
    started_at = models.DateTimeField(default=timezone.now)
    completed_at = models.DateTimeField(null=True, blank=True)
    successful = models.BooleanField(default=False)
    recommendations_count = models.IntegerField(default=0)
    error_message = models.TextField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.get_algorithm_display()} 批次 #{self.id} ({self.started_at.strftime('%Y-%m-%d %H:%M')})" 