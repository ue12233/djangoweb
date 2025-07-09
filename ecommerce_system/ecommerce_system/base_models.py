from django.db import models
from django.utils import timezone

class TimeStampedModel(models.Model):
    """
    基础模型类，包含创建时间和更新时间字段
    所有需要时间戳的模型都应该继承这个类
    """
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class ActiveModel(TimeStampedModel):
    """
    包含活动状态的基础模型类
    适用于需要激活/停用功能的模型
    """
    is_active = models.BooleanField(default=True, verbose_name='是否激活', help_text='选择是否激活该项目')

    class Meta:
        abstract = True


class NamedModel(models.Model):
    """
    包含名称字段的基础模型类
    """
    name = models.CharField(max_length=200)
    
    class Meta:
        abstract = True
        
    def __str__(self):
        return self.name 