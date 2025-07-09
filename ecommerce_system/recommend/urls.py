from django.urls import path
from . import views

app_name = 'recommend'

urlpatterns = [
    # 管理员视图
    path('', views.index, name='index'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('api/recommendations/', views.get_recommendations, name='get_recommendations'),
    
    # 行为记录API
    path('api/record-view/<int:product_id>/', views.record_view, name='record_view'),
    path('api/record-search/<int:product_id>/', views.record_search, name='record_search'),
    
    # 公共API
    path('api/home-recommendations/', views.home_recommendations, name='home_recommendations'),
] 