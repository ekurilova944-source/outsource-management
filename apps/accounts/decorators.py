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
                return redirect('login')
            
            # Проверяем, есть ли у пользователя роль из списка разрешенных
            if request.user.role in allowed_roles:
                return view_func(request, *args, **kwargs)
            else:
                messages.error(request, 'У вас нет прав доступа к этой странице.')
                return redirect('dashboard:home')
        return _wrapped_view
    return decorator