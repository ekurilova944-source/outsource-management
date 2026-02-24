from django.urls import path
from . import views

app_name = 'timetracking'

urlpatterns = [
    path('', views.TimeEntryListView.as_view(), name='list'),
    path('<int:pk>/', views.TimeEntryDetailView.as_view(), name='detail'),
    path('create/', views.TimeEntryCreateView.as_view(), name='create'),
    path('<int:pk>/update/', views.TimeEntryUpdateView.as_view(), name='update'),
    path('<int:pk>/delete/', views.TimeEntryDeleteView.as_view(), name='delete'),
    
    # Для фрилансера
    path('my-time/', views.MyTimeEntriesView.as_view(), name='my_time'),
    path('task/<int:task_id>/add-time/', views.add_time_entry, name='add_time'),
    
    # Действия с записями
    path('<int:pk>/approve/', views.approve_time_entry, name='approve'),
    path('<int:pk>/reject/', views.reject_time_entry, name='reject'),
]