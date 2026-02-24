# apps/payments/views.py
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count, Q
from django.utils import timezone
from datetime import timedelta
from django.core.paginator import Paginator
from django.http import JsonResponse

from .models import Payment
from apps.projects.models import Project
from apps.accounts.decorators import role_required


@login_required
@role_required('accountant', 'chief_project_manager')
def payment_list(request):
    """
    Список всех платежей
    Для бухгалтера: полный доступ
    Для менеджера: только просмотр
    """
    payments = Payment.objects.select_related('project', 'client').all()
    
    # Фильтры
    status = request.GET.get('status')
    project_id = request.GET.get('project')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    
    if status:
        payments = payments.filter(status=status)
    if project_id:
        payments = payments.filter(project_id=project_id)
    if date_from:
        payments = payments.filter(payment_date__gte=date_from)
    if date_to:
        payments = payments.filter(payment_date__lte=date_to)
    
    # Поиск
    search = request.GET.get('search')
    if search:
        payments = payments.filter(
            Q(project__project_name__icontains=search) |
            Q(client__company_name__icontains=search) |
            Q(invoice_number__icontains=search)
        )
    
    # Сортировка
    sort = request.GET.get('sort', '-payment_date')
    payments = payments.order_by(sort)
    
    # Пагинация
    paginator = Paginator(payments, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Статистика для карточек сверху
    total_paid = payments.filter(status='completed').aggregate(Sum('amount'))['amount__sum'] or 0
    total_pending = payments.filter(status='pending').aggregate(Sum('amount'))['amount__sum'] or 0
    payments_count = payments.count()
    
    # Для менеджера показываем упрощенную версию (только просмотр)
    is_accountant = request.user.role == 'accountant'
    
    context = {
        'page_obj': page_obj,
        'total_paid': total_paid,
        'total_pending': total_pending,
        'payments_count': payments_count,
        'is_accountant': is_accountant,
        'status_choices': Payment.Status.choices,
        'projects': Project.objects.filter(status__in=['in_progress', 'completed']),
    }
    return render(request, 'payments/payment_list.html', context)


@login_required
@role_required('accountant')  # Только бухгалтер может создавать
def payment_create(request):
    """Создание нового платежа"""
    if request.method == 'POST':
        try:
            payment = Payment.objects.create(
                project_id=request.POST.get('project'),
                client_id=request.POST.get('client'),
                amount=request.POST.get('amount'),
                payment_date=request.POST.get('payment_date'),
                payment_type=request.POST.get('payment_type'),
                status=request.POST.get('status', 'pending'),
                invoice_number=request.POST.get('invoice_number', ''),
                description=request.POST.get('description', ''),
            )
            messages.success(request, 'Платеж успешно создан')
            return redirect('payments:list')
        except Exception as e:
            messages.error(request, f'Ошибка при создании платежа: {e}')
    
    # GET запрос - показываем форму
    context = {
        'projects': Project.objects.filter(status__in=['in_progress', 'completed']),
        'payment_types': Payment.PaymentType.choices,
        'status_choices': Payment.Status.choices,
    }
    return render(request, 'payments/payment_form.html', context)


@login_required
@role_required('accountant')  # Только бухгалтер может редактировать
def payment_edit(request, pk):
    """Редактирование платежа"""
    payment = get_object_or_404(Payment, pk=pk)
    
    if request.method == 'POST':
        try:
            payment.project_id = request.POST.get('project')
            payment.client_id = request.POST.get('client')
            payment.amount = request.POST.get('amount')
            payment.payment_date = request.POST.get('payment_date')
            payment.payment_type = request.POST.get('payment_type')
            payment.status = request.POST.get('status')
            payment.invoice_number = request.POST.get('invoice_number', '')
            payment.description = request.POST.get('description', '')
            payment.save()
            
            messages.success(request, 'Платеж успешно обновлен')
            return redirect('payments:list')
        except Exception as e:
            messages.error(request, f'Ошибка при обновлении платежа: {e}')
    
    context = {
        'payment': payment,
        'projects': Project.objects.filter(status__in=['in_progress', 'completed']),
        'payment_types': Payment.PaymentType.choices,
        'status_choices': Payment.Status.choices,
        'is_edit': True,
    }
    return render(request, 'payments/payment_form.html', context)


@login_required
@role_required('accountant')  # Только бухгалтер может удалять
def payment_delete(request, pk):
    """Удаление платежа"""
    payment = get_object_or_404(Payment, pk=pk)
    
    if request.method == 'POST':
        payment.delete()
        messages.success(request, 'Платеж успешно удален')
        return redirect('payments:list')
    
    return render(request, 'payments/payment_confirm_delete.html', {'payment': payment})


@login_required
@role_required('accountant', 'chief_project_manager')
def accountant_dashboard(request):
    """Финансовый дашборд для бухгалтера"""
    today = timezone.now().date()
    
    # Статистика по платежам
    payments_this_month = Payment.objects.filter(
        payment_date__year=today.year,
        payment_date__month=today.month
    )
    
    total_received = payments_this_month.filter(
        status='completed'
    ).aggregate(Sum('amount'))['amount__sum'] or 0
    
    total_pending = payments_this_month.filter(
        status='pending'
    ).aggregate(Sum('amount'))['amount__sum'] or 0
    
    # Платежи за последние 6 месяцев для графика
    last_6_months = []
    monthly_data = []
    
    for i in range(5, -1, -1):
        month = today - timedelta(days=30*i)
        month_payments = Payment.objects.filter(
            payment_date__year=month.year,
            payment_date__month=month.month,
            status='completed'
        ).aggregate(Sum('amount'))['amount__sum'] or 0
        
        last_6_months.append(month.strftime('%B %Y'))
        monthly_data.append(float(month_payments))
    
    # Последние платежи
    recent_payments = Payment.objects.select_related('project').order_by('-payment_date')[:10]
    
    # Платежи по статусам для круговой диаграммы
    status_stats = Payment.objects.values('status').annotate(
        total=Sum('amount'),
        count=Count('id')
    )
    
    # Топ проектов по платежам
    top_projects = Project.objects.filter(
        payments__status='completed'
    ).annotate(
        total_paid=Sum('payments__amount')
    ).order_by('-total_paid')[:5]
    
    # Просроченные платежи (pending и дата просрочена)
    overdue_payments = Payment.objects.filter(
        status='pending',
        payment_date__lt=today
    ).select_related('project')[:5]
    
    context = {
        'total_received': total_received,
        'total_pending': total_pending,
        'payments_count': payments_this_month.count(),
        'monthly_labels': last_6_months,
        'monthly_data': monthly_data,
        'recent_payments': recent_payments,
        'status_stats': status_stats,
        'top_projects': top_projects,
        'overdue_payments': overdue_payments,
        'today': today,
    }
    
    return render(request, 'payments/accountant_dashboard.html', context)


@login_required
@role_required('accountant')
def get_project_client(request):
    """AJAX: Получить клиента по проекту для формы"""
    project_id = request.GET.get('project_id')
    if project_id:
        project = get_object_or_404(Project, id=project_id)
        return JsonResponse({'client_id': project.client.id})
    return JsonResponse({'client_id': None})