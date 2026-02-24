# apps/accounts/views.py
from django.shortcuts import render, redirect
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from .models import User

def login_view(request):
    """Страница входа"""
    if request.user.is_authenticated:
        return redirect('accounts:profile')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.get_full_name() or user.username}!')
            
            # Редирект в зависимости от роли
            if user.role == 'accountant':
                return redirect('payments:dashboard')
            elif user.role == 'chief_project_manager':
                return redirect('dashboard:manager')
            elif user.role == 'freelancer':
                return redirect('dashboard:freelancer')
            else:
                return redirect('accounts:profile')
        else:
            messages.error(request, 'Неверное имя пользователя или пароль')
    
    return render(request, 'accounts/login.html')

def logout_view(request):
    """Выход из системы"""
    logout(request)
    messages.success(request, 'Вы успешно вышли из системы')
    return redirect('accounts:login')

@login_required
def profile_view(request):
    """Профиль пользователя"""
    return render(request, 'accounts/profile.html', {'user': request.user})