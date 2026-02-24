from .models import User


def user_role(request):
    """
    Контекст-процессор для передачи информации о роли пользователя в шаблоны
    """
    context = {
        'is_authenticated': request.user.is_authenticated,
    }
    
    if request.user.is_authenticated:
        context.update({
            'user_role': request.user.role,
            'is_manager': request.user.role == User.Role.CHIEF_PROJECT_MANAGER,
            'is_accountant': request.user.role == User.Role.ACCOUNTANT,
            'is_freelancer': request.user.role == User.Role.FREELANCER,
            'user_role_display': request.user.get_role_display(),
        })
    
    return context