from django.contrib import admin
from django.utils.html import format_html
from .models import Product, Category, Order, OrderItem, ProductReview, ReviewImage

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'created_at')
    search_fields = ('name', 'description')
    list_filter = ('created_at',)

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'display_image', 'is_active', 'created_at')
    list_filter = ('category', 'is_active', 'created_at')
    search_fields = ('name', 'description')
    list_editable = ('price', 'stock', 'is_active')
    readonly_fields = ('created_at', 'updated_at')
    actions = ['make_active', 'make_inactive']
    
    def make_active(self, request, queryset):
        queryset.update(is_active=True)
        self.message_user(request, f"已成功激活 {queryset.count()} 个商品")
    make_active.short_description = "激活选中的商品"
    
    def make_inactive(self, request, queryset):
        queryset.update(is_active=False)
        self.message_user(request, f"已成功停用 {queryset.count()} 个商品")
    make_inactive.short_description = "停用选中的商品"
    fieldsets = (
        ('基本信息', {
            'fields': ('name', 'description', 'category', 'price', 'stock')
        }),
        ('图片', {
            'fields': ('image',)
        }),
        ('状态', {
            'fields': ('is_active',),
            'description': '选择商品是否激活'
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

    def display_image(self, obj):
        if obj.image:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover;" />', obj.image.url)
        return "无图片"
    display_image.short_description = '商品图片'

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'total_amount', 'status', 'created_at')
    list_filter = ('status', 'created_at')
    search_fields = ('user__username', 'shipping_address', 'contact_phone')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('订单信息', {
            'fields': ('user', 'total_amount', 'status')
        }),
        ('配送信息', {
            'fields': ('shipping_address', 'contact_phone', 'notes')
        }),
        ('时间信息', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product', 'quantity', 'price')
    list_filter = ('order__created_at',)
    search_fields = ('order__user__username', 'product__name')

class ReviewImageInline(admin.TabularInline):
    model = ReviewImage
    extra = 1

@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'is_verified_purchase', 'created_at')
    list_filter = ('rating', 'is_verified_purchase', 'created_at')
    search_fields = ('product__name', 'user__username', 'comment')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [ReviewImageInline]
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product', 'user')
