from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta

from apps.accounts.decorators import role_required
from apps.projects.models import Project
from apps.clients.models import Client
from apps.freelancers.models import Freelancer
from apps.tasks.models import Task
from apps.payments.models import Payment
from apps.timetracking.models import TimeEntry


@login_required
def home(request):
    """Главная страница - перенаправляет на соответствующий дашборд"""
    if request.user.role == 'chief_project_manager':
        return redirect('dashboard:manager')
    elif request.user.role == 'accountant':
        return redirect('dashboard:accountant')
    elif request.user.role == 'freelancer':
        return redirect('dashboard:freelancer')
    else:
        # Если роль не определена, перенаправляем на страницу входа
        return redirect('login')


@login_required
@role_required('chief_project_manager')
def manager_dashboard(request):
    """Дашборд для менеджера проектов с расширенной аналитикой"""
    now = timezone.now()
    first_day_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    # Основные метрики
    total_projects = Project.objects.count()
    active_projects = Project.objects.filter(status='in_progress').count()
    
    # Проекты по статусам
    projects_by_status = {
        'planning': Project.objects.filter(status='planning').count(),
        'in_progress': active_projects,
        'completed': Project.objects.filter(status='completed').count(),
        'on_hold': Project.objects.filter(status='on_hold').count(),
    }
    
    # Финансовые метрики
    total_budget = Project.objects.aggregate(total=Sum('budget'))['total'] or 0
    monthly_payments = Payment.objects.filter(
        payment_date__gte=first_day_of_month
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    # Задачи
    total_tasks = Task.objects.count()
    overdue_tasks = Task.objects.filter(
        deadline__lt=now.date(),
        status__in=['todo', 'in_progress']
    ).count()
    
    # Последние проекты с дополнительной информацией
    recent_projects = Project.objects.select_related(
        'client'
    ).prefetch_related(
        'tasks'
    ).annotate(
        tasks_count=Count('tasks'),
        completed_tasks=Count('tasks', filter=Q(tasks__status='completed'))
    ).order_by('-created_at')[:5]
    
    # Данные для графика платежей (последние 6 месяцев)
    payment_chart_data = get_payment_chart_data()
    
    # Последние активности
    recent_activities = get_recent_activities()
    
    # Статистика по фрилансерам
    freelancer_stats = {
        'total': Freelancer.objects.filter(status='active').count(),
        'available': Freelancer.objects.filter(status='active').count(),  # Можно уточнить логику
        'busy': Freelancer.objects.filter(status='busy').count(),
    }
    
    context = {
        'total_projects': total_projects,
        'active_projects': active_projects,
        'projects_by_status': projects_by_status,
        'total_budget': total_budget,
        'monthly_payments': monthly_payments,
        'total_tasks': total_tasks,
        'overdue_tasks': overdue_tasks,
        'recent_projects': recent_projects,
        'payment_chart_data': payment_chart_data,
        'recent_activities': recent_activities,
        'freelancer_stats': freelancer_stats,
        'total_clients': Client.objects.filter(is_active=True).count(),
        'total_freelancers': Freelancer.objects.filter(status='active').count(),
    }
    
    return render(request, 'dashboard/manager_dashboard.html', context)


@login_required
@role_required('accountant')
def accountant_dashboard(request):
    """Дашборд для бухгалтера"""
    now = timezone.now()
    first_day_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    
    # Финансовые метрики
    total_payments = Payment.objects.aggregate(total=Sum('amount'))['total'] or 0
    monthly_payments = Payment.objects.filter(
        payment_date__gte=first_day_of_month
    ).aggregate(total=Sum('amount'))['total'] or 0
    
    # Платежи по статусам
    payments_by_status = {
        'pending': Payment.objects.filter(status='pending').count(),
        'completed': Payment.objects.filter(status='completed').count(),
    }
    
    # Последние платежи
    recent_payments = Payment.objects.select_related(
        'project', 'client'
    ).order_by('-payment_date')[:10]
    
    # Данные для графика
    last_6_months = []
    monthly_data = []
    
    for i in range(5, -1, -1):
        month = now - timedelta(days=30*i)
        month_payments = Payment.objects.filter(
            payment_date__year=month.year,
            payment_date__month=month.month,
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        last_6_months.append(month.strftime('%B %Y'))
        monthly_data.append(float(month_payments))
    
    context = {
        'total_payments': total_payments,
        'monthly_payments': monthly_payments,
        'payments_by_status': payments_by_status,
        'recent_payments': recent_payments,
        'total_projects': Project.objects.count(),
        'monthly_labels': last_6_months,
        'monthly_data': monthly_data,
    }
    
    return render(request, 'dashboard/accountant_dashboard.html', context)


@login_required
@role_required('freelancer')
def freelancer_dashboard(request):
    """Дашборд для фрилансера"""
    from apps.freelancers.models import Freelancer
    from apps.tasks.models import Task
    from apps.timetracking.models import TimeEntry
    from apps.payments.models import Payment
    from django.utils import timezone
    from datetime import timedelta
    from django.db.models import Sum
    
    # Улучшенный поиск профиля фрилансера
    freelancer = None
    
    # Пробуем найти через related_name
    if hasattr(request.user, 'freelancer_profile'):
        freelancer = request.user.freelancer_profile
    else:
        # Пробуем найти через прямой запрос
        try:
            freelancer = Freelancer.objects.get(user=request.user)
        except Freelancer.DoesNotExist:
            # Проверяем, есть ли пользователь в системе
            if request.user.is_authenticated:
                return render(request, 'dashboard/freelancer_dashboard.html', {
                    'error': 'Профиль фрилансера не найден. Пожалуйста, обратитесь к администратору для создания профиля.'
                })
            return redirect('login')
        except Freelancer.MultipleObjectsReturned:
            freelancer = Freelancer.objects.filter(user=request.user).first()
    
    if not freelancer:
        return render(request, 'dashboard/freelancer_dashboard.html', {
            'error': 'Профиль фрилансера не найден.'
        })
    
    # Теперь работаем с найденным freelancer
    now = timezone.now()
    week_ago = now - timedelta(days=7)
    month_ago = now - timedelta(days=30)
    
    # Статистика по времени
    weekly_hours = TimeEntry.objects.filter(
        freelancer=freelancer,
        work_date__gte=week_ago.date()
    ).aggregate(total=Sum('hours_worked'))['total'] or 0
    
    monthly_hours = TimeEntry.objects.filter(
        freelancer=freelancer,
        work_date__gte=month_ago.date()
    ).aggregate(total=Sum('hours_worked'))['total'] or 0
    
    # Текущие задачи
    current_tasks = Task.objects.filter(
        assigned_to=freelancer
    ).exclude(
        status='completed'
    ).select_related('project')[:5]
    
    # Статистика по задачам
    tasks_stats = {
        'total': Task.objects.filter(assigned_to=freelancer).count(),
        'completed': Task.objects.filter(assigned_to=freelancer, status='completed').count(),
        'in_progress': Task.objects.filter(assigned_to=freelancer, status='in_progress').count(),
    }
    
    # Финансовая статистика
    monthly_earnings = 0
    approved_entries = TimeEntry.objects.filter(
        freelancer=freelancer,
        work_date__gte=month_ago.date(),
        status='approved'
    )
    if approved_entries.exists():
        total_hours = approved_entries.aggregate(total=Sum('hours_worked'))['total'] or 0
        monthly_earnings = total_hours * freelancer.hourly_rate
    
    # Последние записи времени
    recent_time_entries = TimeEntry.objects.filter(
        freelancer=freelancer
    ).select_related(
        'task', 'task__project'
    ).order_by('-work_date', '-created_at')[:10]
    
    context = {
        'freelancer': freelancer,
        'weekly_hours': weekly_hours,
        'monthly_hours': monthly_hours,
        'current_tasks': current_tasks,
        'tasks_stats': tasks_stats,
        'monthly_earnings': monthly_earnings,
        'recent_time_entries': recent_time_entries,
        'now': now,
    }
    
    return render(request, 'dashboard/freelancer_dashboard.html', context)


def get_payment_chart_data():
    """Получение данных для графика платежей"""
    now = timezone.now()
    labels = []
    data = []
    
    for i in range(5, -1, -1):
        month = now - timedelta(days=30 * i)
        month_start = month.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        if i == 0:
            month_end = now
        else:
            next_month = (month + timedelta(days=32)).replace(day=1)
            month_end = next_month - timedelta(days=1)
        
        total = Payment.objects.filter(
            payment_date__gte=month_start.date(),
            payment_date__lte=month_end.date(),
            status='completed'
        ).aggregate(total=Sum('amount'))['total'] or 0
        
        labels.append(month.strftime('%B %Y'))
        data.append(float(total))
    
    return {
        'labels': labels,
        'data': data,
    }


def get_recent_activities(limit=10):
    """Получение последних активностей"""
    activities = []
    
    # Новые проекты
    for project in Project.objects.order_by('-created_at')[:3]:
        activities.append({
            'type': 'project',
            'text': f'Создан проект: {project.project_name}',
            'time': project.created_at,
            'icon': 'fa-folder-open',
            'color': 'primary'
        })
    
    # Новые задачи
    for task in Task.objects.order_by('-created_at')[:3]:
        activities.append({
            'type': 'task',
            'text': f'Добавлена задача: {task.task_name}',
            'time': task.created_at,
            'icon': 'fa-tasks',
            'color': 'success'
        })
    
    # Новые платежи
    for payment in Payment.objects.order_by('-created_at')[:3]:
        activities.append({
            'type': 'payment',
            'text': f'Поступил платеж: {payment.amount} ₽',
            'time': payment.created_at,
            'icon': 'fa-credit-card',
            'color': 'info'
        })
    
    # Сортируем по времени
    activities.sort(key=lambda x: x['time'], reverse=True)
    return activities[:limit]