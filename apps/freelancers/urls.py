from django.urls import path
from . import views

app_name = 'freelancers'

urlpatterns = [
    # Основные маршруты
    path('', views.freelancer_list, name='list'),
    path('create/', views.freelancer_create, name='create'),
    path('<int:pk>/', views.freelancer_detail, name='detail'),
    path('<int:pk>/update/', views.freelancer_update, name='update'),
    path('<int:pk>/delete/', views.freelancer_delete, name='delete'),
    path('<int:pk>/restore/', views.freelancer_restore, name='restore'),
    
    # Личный кабинет фрилансера
    path('dashboard/', views.freelancer_dashboard, name='dashboard'),
    path('my-tasks/', views.freelancer_my_tasks, name='my-tasks'),
    path('my-time/', views.freelancer_my_time, name='my-time'),
    
    # API для статистики
    path('api/<int:pk>/stats/', views.freelancer_stats_api, name='stats-api'),
]