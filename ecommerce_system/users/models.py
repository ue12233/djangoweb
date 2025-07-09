from django.db import models
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver
from ecommerce_system.base_models import TimeStampedModel

# Create your models here.

class Profile(TimeStampedModel):
    """用户个人资料"""
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    phone_number = models.CharField(max_length=15, blank=True, null=True)
    address = models.TextField(blank=True, null=True)
    profile_picture = models.ImageField(upload_to='profile_pics', default='default.jpg')
    
    def __str__(self):
        return f"{self.user.username}'s Profile"

class UserAddress(TimeStampedModel):
    """用户地址模型"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='addresses')
    receiver_name = models.CharField(max_length=100, verbose_name='收件人姓名')
    phone_number = models.CharField(max_length=15, verbose_name='联系电话')
    province = models.CharField(max_length=50, verbose_name='省份')
    city = models.CharField(max_length=50, verbose_name='城市')
    district = models.CharField(max_length=50, verbose_name='区/县')
    address_detail = models.CharField(max_length=200, verbose_name='详细地址')
    is_default = models.BooleanField(default=False, verbose_name='是否默认地址')
    
    class Meta:
        verbose_name = '用户地址'
        verbose_name_plural = '用户地址'
        ordering = ['-is_default', '-created_at']
    
    def __str__(self):
        return f"{self.receiver_name} - {self.province}{self.city}{self.district}{self.address_detail}"
    
    def full_address(self):
        """返回完整地址字符串"""
        return f"{self.province} {self.city} {self.district} {self.address_detail}"
    
    def save(self, *args, **kwargs):
        # 如果设置为默认地址，取消其他默认地址
        if self.is_default:
            UserAddress.objects.filter(user=self.user, is_default=True).update(is_default=False)
        # 如果是用户的第一个地址，自动设为默认
        elif not UserAddress.objects.filter(user=self.user).exists():
            self.is_default = True
        super().save(*args, **kwargs)

@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """当创建用户时自动创建个人资料"""
    if created:
        Profile.objects.create(user=instance)

@receiver(post_save, sender=User)
def save_user_profile(sender, instance, created, **kwargs):
    """当保存用户时自动保存个人资料"""
    try:
        if hasattr(instance, 'profile'):
            instance.profile.save()
    except Exception as e:
        # 如果用户资料不存在或保存失败，记录错误但不中断流程
        print(f"保存用户 {instance.username} 的资料时出错: {str(e)}")
        # 如果资料不存在，尝试创建
        if created and not hasattr(instance, 'profile'):
            try:
                Profile.objects.create(user=instance)
            except Exception as e2:
                print(f"为用户 {instance.username} 创建资料时出错: {str(e2)}")
