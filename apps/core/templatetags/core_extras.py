from django import template
from django.utils.safestring import mark_safe

register = template.Library()

@register.filter
def get_role_display(role):
    """Возвращает русское название роли"""
    roles = {
        'chief_project_manager': 'Ведущий менеджер проектов',
        'accountant': 'Бухгалтер',
        'freelancer': 'Фрилансер',
    }
    return roles.get(role, role)

@register.filter
def status_badge(status):
    """Возвращает HTML для бейджа статуса"""
    badges = {
        'active': ('success', 'Активный'),
        'in_progress': ('primary', 'В работе'),
        'pending': ('warning', 'Ожидание'),
        'completed': ('info', 'Завершен'),
        'overdue': ('danger', 'Просрочен'),
        'cancelled': ('secondary', 'Отменен'),
    }
    
    if status in badges:
        color, text = badges[status]
        return mark_safe(f'<span class="badge bg-{color}">{text}</span>')
    return mark_safe(f'<span class="badge bg-secondary">{status}</span>')

@register.simple_tag
def get_metric_color(value, threshold):
    """Возвращает цвет для метрики на основе порогового значения"""
    if value > threshold:
        return 'success'
    elif value > threshold * 0.7:
        return 'warning'
    return 'danger'