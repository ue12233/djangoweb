from django.apps import AppConfig

class UsersConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'users'

    def ready(self):
        # 在ready方法中导入，避免循环导入问题
        from django.contrib import admin
        from django.contrib.auth import get_user_model
        from django.contrib.auth.admin import UserAdmin
        from .models import Profile
        
        User = get_user_model()
        
        class ProfileInline(admin.StackedInline):
            model = Profile
            can_delete = False
            verbose_name_plural = '个人资料'

        class CustomUserAdmin(UserAdmin):
            inlines = (ProfileInline,)
            list_display = ('username', 'email', 'is_staff', 'is_active', 'date_joined')
            list_filter = ('is_staff', 'is_active', 'date_joined')
            search_fields = ('username', 'email')
            ordering = ('-date_joined',)
            fieldsets = (
                ('基本信息', {
                    'fields': ('username', 'email', 'password')
                }),
                ('权限', {
                    'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
                }),
                ('重要日期', {
                    'fields': ('last_login', 'date_joined')
                }),
            )
            add_fieldsets = (
                (None, {
                    'classes': ('wide',),
                    'fields': ('username', 'email', 'password1', 'password2'),
                }),
            )

        # 尝试取消注册默认的UserAdmin
        try:
            admin.site.unregister(User)
        except admin.sites.NotRegistered:
            pass

        # 注册自定义的UserAdmin
        admin.site.register(User, CustomUserAdmin)
