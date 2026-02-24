from django.shortcuts import redirect
from django.contrib import messages
from functools import wraps

def role_required(*allowed_roles):
    """
    Декоратор для проверки роли пользователя.
    Использование: @role_required('chief_project_manager', 'accountant')
    """
    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect('accounts:login')
            
            if request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, 'У вас нет прав для доступа к этой странице.')
                return redirect('dashboard:index')
        return _wrapped_view
    return decorator


def freelancer_required(view_func):
    """Декоратор для проверки, что пользователь является фрилансером"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        
        if request.user.role == 'freelancer':
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'Эта страница доступна только фрилансерам.')
            return redirect('dashboard:index')
    return _wrapped_view


def manager_required(view_func):
    """Декоратор для проверки, что пользователь является менеджером"""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        
        if request.user.role == 'chief_project_manager':
            return view_func(request, *args, **kwargs)
        else:
            messages.error(request, 'Эта страница доступна только менеджерам проектов.')
            return redirect('dashboard:index')
    return _wrapped_view
