from django.urls import path
from . import views

app_name = 'projects'

urlpatterns = [
    # Список проектов
    path('', views.ProjectListView.as_view(), name='list'),
    
    # Детальная страница проекта
    path('<int:pk>/', views.ProjectDetailView.as_view(), name='detail'),
    
    # Создание/редактирование проекта
    path('create/', views.ProjectCreateView.as_view(), name='create'),
    path('<int:pk>/update/', views.ProjectUpdateView.as_view(), name='update'),
    
    # Удаление проекта
    path('<int:pk>/delete/', views.ProjectDeleteView.as_view(), name='delete'),
    
    # AJAX-запросы для табов
    path('<int:pk>/tasks/', views.get_project_tasks, name='get_tasks'),
    path('<int:pk>/payments/', views.get_project_payments, name='get_payments'),
    path('<int:pk>/team/', views.get_project_team, name='get_team'),
    path('<int:pk>/timetracking/', views.get_project_timetracking, name='get_timetracking'),
]