from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('manager/', views.manager_dashboard, name='manager'),
    path('accountant/', views.accountant_dashboard, name='accountant'),
    path('freelancer/', views.freelancer_dashboard, name='freelancer'),
]