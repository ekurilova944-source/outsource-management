from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    # Основные маршруты
    path('', views.TaskListView.as_view(), name='list'),
    path('<int:pk>/', views.TaskDetailView.as_view(), name='detail'),
    path('create/', views.TaskCreateView.as_view(), name='create'),
    path('<int:pk>/update/', views.TaskUpdateView.as_view(), name='update'),
    path('<int:pk>/delete/', views.TaskDeleteView.as_view(), name='delete'),
    
    # Для фрилансера
    path('my-tasks/', views.MyTasksView.as_view(), name='my_tasks'),
    
    # Действия с задачами
    path('<int:pk>/update-status/', views.update_task_status, name='update_status'),
    path('<int:pk>/add-comment/', views.add_task_comment, name='add_comment'),
]