from django.urls import path
from . import views

app_name = 'products'

urlpatterns = [
    path('', views.home, name='home'),
    path('products/', views.product_list, name='product_list'),
    path('products/<int:pk>/', views.product_detail, name='product_detail'),
    path('products/new/', views.product_create, name='product_create'),
    path('products/<int:pk>/edit/', views.product_update, name='product_update'),
    path('products/<int:pk>/delete/', views.product_delete, name='product_delete'),
    path('category/<int:pk>/', views.category_products, name='category_products'),
    path('categories/', views.category_list, name='category_list'),
    path('categories/manage/', views.manage_categories, name='manage_categories'),
    path('categories/<int:pk>/edit/', views.edit_category, name='edit_category'),
    path('categories/<int:pk>/delete/', views.delete_category, name='delete_category'),
    path('search/', views.search_products, name='search'),
    
    # 购物车相关URL
    path('cart/', views.cart_view, name='cart_view'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='add_to_cart'),
    path('cart/update/<int:item_id>/', views.update_cart_item, name='update_cart_item'),
    path('cart/remove/<int:item_id>/', views.remove_from_cart, name='remove_from_cart'),
    path('cart/test/', views.cart_test, name='cart_test'),
    
    # 订单相关URL
    path('checkout/', views.checkout, name='checkout'),
    path('orders/', views.user_orders, name='order_list'),
    path('orders/<int:order_id>/', views.order_detail, name='order_detail'),
    path('orders/cancel/<int:order_id>/', views.cancel_order, name='cancel_order'),
    
    # 管理员订单管理URL
    path('admin/orders/', views.admin_order_list, name='admin_order_list'),
    path('admin/orders/<int:order_id>/', views.admin_order_detail, name='admin_order_detail'),
    path('admin/orders/<int:order_id>/delete/', views.admin_delete_order, name='admin_delete_order'),
    
    # 商品评价相关URL
    path('product/<int:product_id>/review/add/', views.add_review, name='add_review'),
    path('review/<int:review_id>/edit/', views.edit_review, name='edit_review'),
    path('review/<int:review_id>/delete/', views.delete_review, name='delete_review'),
    path('product/<int:product_id>/reviews/', views.product_reviews, name='product_reviews'),
    path('review/<int:review_id>/like/', views.like_review, name='like_review'),
    path('spider-data/', views.spider_data, name='spider_data'),
] 