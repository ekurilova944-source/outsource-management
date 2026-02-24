from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required

@login_required
def home_redirect(request):
    """Редирект на соответствующий дашборд в зависимости от роли пользователя"""
    user = request.user
    
    if hasattr(user, 'profile'):
        if user.profile.role == 'chief_project_manager':
            return redirect('dashboard:manager')
        elif user.profile.role == 'accountant':
            return redirect('dashboard:accountant')
        elif user.profile.role == 'freelancer':
            return redirect('dashboard:freelancer')
    
    # Если роль не определена, но пользователь staff - в админку
    if user.is_staff:
        return redirect('admin:index')
    
    # По умолчанию - на дашборд (заглушка)
    return redirect('dashboard:manager')

def help_page(request):
    """Страница помощи"""
    return render(request, 'core/help.html', {})

def about_page(request):
    """Страница о проекте"""
    return render(request, 'core/about.html', {})

def contact_page(request):
    """Страница контактов"""
    return render(request, 'core/contact.html', {})

def custom_404_view(request, exception):
    """Кастомная страница 404"""
    return render(request, 'core/404.html', status=404)

def custom_500_view(request):
    """Кастомная страница 500"""
    return render(request, 'core/500.html', status=500)