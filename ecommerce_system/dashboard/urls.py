from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.dashboard, name='index'),
    path('reports/sales/', views.sales_report, name='sales_report'),
    path('reports/sales/data/', views.sales_report_data, name='sales_report_data'),
    path('reports/products/', views.product_report, name='product_report'),
    path('reports/customers/', views.customer_report, name='customer_report'),
    path('reports/inventory/', views.inventory_report, name='inventory_report'),
    
    # API接口
    path('api/top-products/', views.api_top_products, name='api_top_products'),
    path('api/user-acquisition/', views.api_user_acquisition, name='api_user_acquisition'),
    path('api/inventory-status/', views.api_inventory_status, name='api_inventory_status'),
] 