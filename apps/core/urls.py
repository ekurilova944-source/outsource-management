from django.urls import path
from django.views.generic import TemplateView

app_name = 'core'

urlpatterns = [
    # Главная страница
    path('', TemplateView.as_view(template_name='core/home.html'), name='home'),
    
    # Страница "О проекте"
    path('about/', TemplateView.as_view(template_name='core/about.html'), name='about'),
    
    # Страница помощи (комментируем, пока не создали представление)
    #path('help/', views.help_page, name='help'),
]