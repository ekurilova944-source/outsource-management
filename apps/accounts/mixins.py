from django.core.exceptions import PermissionDenied
from django.contrib import messages
from django.shortcuts import redirect
from django.utils.translation import gettext_lazy as _


class RoleRequiredMixin:
    """
    Миксин для проверки роли пользователя в CBV
    """
    allowed_roles = []
    
    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:login')
        
        if request.user.role in self.allowed_roles:
            return super().dispatch(request, *args, **kwargs)
        
        messages.error(request, _('У вас нет прав для доступа к этой странице.'))
        raise PermissionDenied
    
    
class ManagerRequiredMixin(RoleRequiredMixin):
    """Миксин для доступа только менеджеров"""
    allowed_roles = [User.Role.CHIEF_PROJECT_MANAGER]
    

class AccountantRequiredMixin(RoleRequiredMixin):
    """Миксин для доступа только бухгалтеров"""
    allowed_roles = [User.Role.ACCOUNTANT]
    

class FreelancerRequiredMixin(RoleRequiredMixin):
    """Миксин для доступа только фрилансеров"""
    allowed_roles = [User.Role.FREELANCER]