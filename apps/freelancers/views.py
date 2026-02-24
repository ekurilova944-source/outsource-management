from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Count, Sum, Avg
from django.core.paginator import Paginator
from django.utils import timezone
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from .models import Freelancer, Specialization, PortfolioItem, FreelancerReview
from .forms import FreelancerForm, FreelancerFilterForm, PortfolioItemForm, FreelancerReviewForm


@login_required
def freelancer_list(request):
    """
    Список фрилансеров с фильтрацией и поиском
    """
    # Базовый queryset с оптимизацией
    freelancers = Freelancer.objects.select_related('user').prefetch_related('specializations').all()
    
    # Обработка формы фильтрации
    filter_form = FreelancerFilterForm(request.GET or None)
    
    if filter_form.is_valid():
        # Фильтр по специализации
        specialization = filter_form.cleaned_data.get('specialization')
        if specialization:
            freelancers = freelancers.filter(specializations=specialization)
        
        # Фильтр по статусу
        status = filter_form.cleaned_data.get('status')
        if status:
            freelancers = freelancers.filter(status=status)
        
        # Фильтр по диапазону ставки
        rate_range = filter_form.cleaned_data.get('rate_range')
        if rate_range:
            if rate_range == '0-1000':
                freelancers = freelancers.filter(hourly_rate__lte=1000)
            elif rate_range == '1000-2000':
                freelancers = freelancers.filter(hourly_rate__gt=1000, hourly_rate__lte=2000)
            elif rate_range == '2000-3000':
                freelancers = freelancers.filter(hourly_rate__gt=2000, hourly_rate__lte=3000)
            elif rate_range == '3000-5000':
                freelancers = freelancers.filter(hourly_rate__gt=3000, hourly_rate__lte=5000)
            elif rate_range == '5000+':
                freelancers = freelancers.filter(hourly_rate__gt=5000)
        
        # Поиск по тексту (ищем в связанном пользователе и полях фрилансера)
        search = filter_form.cleaned_data.get('search')
        if search:
            freelancers = freelancers.filter(
                Q(user__first_name__icontains=search) |
                Q(user__last_name__icontains=search) |
                Q(user__email__icontains=search) |
                Q(skills__icontains=search) |
                Q(bio__icontains=search)
            )
        
        # Сортировка
        sort_by = filter_form.cleaned_data.get('sort_by')
        if sort_by:
            freelancers = freelancers.order_by(sort_by)
        else:
            freelancers = freelancers.order_by('-rating')
    
    # Пагинация
    paginator = Paginator(freelancers, 12)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'filter_form': filter_form,
        'specializations': Specialization.objects.all(),
        'total_count': freelancers.count(),
        'active_count': freelancers.filter(status='active').count(),
        'busy_count': freelancers.filter(status='busy').count(),
    }
    
    return render(request, 'freelancers/freelancer_list.html', context)


@login_required
def freelancer_detail(request, pk):
    """
    Детальная страница фрилансера
    """
    freelancer = get_object_or_404(
        Freelancer.objects.select_related('user').prefetch_related(
            'specializations', 'portfolio_items', 'reviews', 'tasks'
        ),
        pk=pk
    )
    
    # Проверка прав доступа для фрилансера (только свой профиль)
    if request.user.role == 'freelancer':
        if not hasattr(request.user, 'freelancer_profile') or request.user.freelancer_profile.pk != pk:
            messages.error(request, 'У вас нет доступа к этой странице')
            return redirect('freelancers:dashboard')
    
    # Статистика
    stats = {
        'total_hours': freelancer.total_hours_worked,
        'total_earned': freelancer.total_hours_worked * freelancer.hourly_rate,
        'completed_tasks': freelancer.completed_tasks_count,
        'avg_rating': freelancer.reviews.aggregate(avg=Avg('rating'))['avg'] or 0,
    }
    
    # Форма отзыва (для менеджеров и бухгалтеров)
    review_form = None
    if request.user.role in ['chief_project_manager', 'accountant']:
        if request.method == 'POST' and 'add_review' in request.POST:
            review_form = FreelancerReviewForm(request.POST)
            if review_form.is_valid():
                review = review_form.save(commit=False)
                review.freelancer = freelancer
                review.created_by = request.user
                review.save()
                messages.success(request, 'Отзыв успешно добавлен')
                return redirect('freelancers:detail', pk=freelancer.pk)
        else:
            review_form = FreelancerReviewForm()
    
    context = {
        'freelancer': freelancer,
        'stats': stats,
        'review_form': review_form,
    }
    
    return render(request, 'freelancers/freelancer_detail.html', context)


@login_required
def freelancer_create(request):
    """
    Создание нового фрилансера
    """
    if request.method == 'POST':
        form = FreelancerForm(request.POST, request.FILES)
        if form.is_valid():
            freelancer = form.save()
            messages.success(
                request, 
                f'Фрилансер {freelancer.user.get_full_name()} успешно создан'
            )
            return redirect('freelancers:detail', pk=freelancer.pk)
    else:
        form = FreelancerForm()
    
    context = {
        'form': form,
        'title': 'Добавление фрилансера',
    }
    return render(request, 'freelancers/freelancer_form.html', context)


@login_required
def freelancer_update(request, pk):
    """
    Редактирование фрилансера
    """
    freelancer = get_object_or_404(Freelancer, pk=pk)
    
    if request.method == 'POST':
        form = FreelancerForm(request.POST, request.FILES, instance=freelancer)
        if form.is_valid():
            form.save()
            messages.success(request, 'Данные фрилансера обновлены')
            return redirect('freelancers:detail', pk=freelancer.pk)
    else:
        form = FreelancerForm(instance=freelancer)
    
    context = {
        'form': form,
        'freelancer': freelancer,
        'title': f'Редактирование: {freelancer.user.get_full_name()}',
    }
    return render(request, 'freelancers/freelancer_form.html', context)


@login_required
@require_POST
def freelancer_delete(request, pk):
    """
    Мягкое удаление фрилансера (деактивация)
    """
    freelancer = get_object_or_404(Freelancer, pk=pk)
    
    # Проверка прав
    if request.user.role != 'chief_project_manager':
        messages.error(request, 'У вас нет прав для удаления фрилансеров')
        return redirect('freelancers:detail', pk=pk)
    
    # Мягкое удаление - меняем статус на inactive
    freelancer.status = 'inactive'
    freelancer.save()
    
    # Также можно деактивировать пользователя
    if freelancer.user:
        freelancer.user.is_active = False
        freelancer.user.save()
    
    messages.success(request, f'Фрилансер {freelancer.user.get_full_name()} деактивирован')
    
    # Перенаправляем в зависимости от того, откуда пришли
    next_url = request.POST.get('next', 'freelancers:list')
    return redirect(next_url)


@login_required
@require_POST
def freelancer_restore(request, pk):
    """
    Восстановление фрилансера из архива
    """
    freelancer = get_object_or_404(Freelancer, pk=pk)
    
    # Проверка прав
    if request.user.role != 'chief_project_manager':
        messages.error(request, 'У вас нет прав для восстановления фрилансеров')
        return redirect('freelancers:detail', pk=pk)
    
    # Восстанавливаем
    freelancer.status = 'active'
    freelancer.save()
    
    if freelancer.user:
        freelancer.user.is_active = True
        freelancer.user.save()
    
    messages.success(request, f'Фрилансер {freelancer.user.get_full_name()} восстановлен')
    return redirect('freelancers:detail', pk=pk)


@login_required
def freelancer_dashboard(request):
    """
    Личный кабинет фрилансера
    Доступно: только фрилансеры
    """
    # Проверяем, что пользователь имеет роль фрилансера
    if request.user.role != 'freelancer':
        messages.error(request, 'Эта страница доступна только фрилансерам.')
        return redirect('dashboard:home')
    
    # Получаем профиль фрилансера
    try:
        freelancer = Freelancer.objects.select_related('user').get(user=request.user)
    except Freelancer.DoesNotExist:
        messages.error(request, 'Профиль фрилансера не найден')
        return redirect('dashboard:home')
    
    # Получаем активные задачи
    active_tasks = freelancer.tasks.exclude(
        status='completed'
    ).select_related('project')[:10]
    
    # Получаем последние записи времени
    recent_time_entries = freelancer.time_entries.select_related(
        'task', 'task__project'
    ).order_by('-work_date', '-created_at')[:10]
    
    # Статистика за текущий месяц
    from django.utils import timezone
    from datetime import timedelta
    from django.db.models import Sum
    
    now = timezone.now()
    month_ago = now - timedelta(days=30)
    
    month_stats = {
        'hours': TimeEntry.objects.filter(
            freelancer=freelancer,
            work_date__gte=month_ago.date()
        ).aggregate(total=Sum('hours_worked'))['total'] or 0,
        'entries_count': TimeEntry.objects.filter(
            freelancer=freelancer,
            work_date__gte=month_ago.date()
        ).count(),
        'estimated_earnings': 0,  # Рассчитаем ниже
    }
    
    # Расчет примерного заработка
    approved_hours = TimeEntry.objects.filter(
        freelancer=freelancer,
        work_date__gte=month_ago.date(),
        status='approved'
    ).aggregate(total=Sum('hours_worked'))['total'] or 0
    
    month_stats['estimated_earnings'] = approved_hours * freelancer.hourly_rate
    
    context = {
        'freelancer': freelancer,
        'active_tasks': active_tasks,
        'recent_time_entries': recent_time_entries,
        'month_stats': month_stats,
    }
    
    return render(request, 'freelancers/freelancer_dashboard.html', context)


@login_required
def freelancer_my_tasks(request):
    """
    Страница с задачами текущего фрилансера
    """
    if request.user.role != 'freelancer':
        messages.error(request, 'Эта страница доступна только фрилансерам.')
        return redirect('dashboard:home')
    
    try:
        freelancer = Freelancer.objects.get(user=request.user)
    except Freelancer.DoesNotExist:
        messages.error(request, 'Профиль фрилансера не найден')
        return redirect('dashboard:home')
    
    # Получаем все задачи фрилансера
    tasks = freelancer.tasks.select_related('project').order_by('deadline', '-priority')
    
    # Группируем по статусам
    todo_tasks = tasks.filter(status='todo')
    in_progress_tasks = tasks.filter(status='in_progress')
    review_tasks = tasks.filter(status='review')
    completed_tasks = tasks.filter(status='completed')
    
    context = {
        'freelancer': freelancer,
        'todo_tasks': todo_tasks,
        'in_progress_tasks': in_progress_tasks,
        'review_tasks': review_tasks,
        'completed_tasks': completed_tasks,
    }
    
    return render(request, 'freelancers/freelancer_my_tasks.html', context)


@login_required
def freelancer_my_time(request):
    """
    Страница с записями времени текущего фрилансера
    """
    if request.user.role != 'freelancer':
        messages.error(request, 'Эта страница доступна только фрилансерам.')
        return redirect('dashboard:home')
    
    try:
        freelancer = Freelancer.objects.get(user=request.user)
    except Freelancer.DoesNotExist:
        messages.error(request, 'Профиль фрилансера не найден')
        return redirect('dashboard:home')
    
    # Фильтры
    status = request.GET.get('status', '')
    from_date = request.GET.get('from_date', '')
    to_date = request.GET.get('to_date', '')
    
    # Базовый queryset
    time_entries = TimeEntry.objects.filter(
        freelancer=freelancer
    ).select_related('task', 'task__project').order_by('-work_date', '-created_at')
    
    # Применяем фильтры
    if status:
        time_entries = time_entries.filter(status=status)
    if from_date:
        time_entries = time_entries.filter(work_date__gte=from_date)
    if to_date:
        time_entries = time_entries.filter(work_date__lte=to_date)
    
    # Пагинация
    paginator = Paginator(time_entries, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Статистика
    total_hours = time_entries.aggregate(total=Sum('hours_worked'))['total'] or 0
    total_earnings = total_hours * freelancer.hourly_rate
    
    context = {
        'freelancer': freelancer,
        'page_obj': page_obj,
        'total_hours': total_hours,
        'total_earnings': total_earnings,
        'status_choices': TimeEntry.Status.choices,
        'current_status': status,
        'from_date': from_date,
        'to_date': to_date,
    }
    
    return render(request, 'freelancers/freelancer_my_time.html', context)


@login_required
def freelancer_stats_api(request, pk):
    """
    API для получения статистики фрилансера (для графиков)
    """
    # Проверка прав
    if request.user.role == 'freelancer':
        try:
            freelancer = Freelancer.objects.get(user=request.user)
            if freelancer.pk != int(pk):
                return JsonResponse({'error': 'Access denied'}, status=403)
        except (Freelancer.DoesNotExist, ValueError):
            return JsonResponse({'error': 'Access denied'}, status=403)
    elif request.user.role not in ['chief_project_manager', 'accountant']:
        return JsonResponse({'error': 'Access denied'}, status=403)
    
    freelancer = get_object_or_404(Freelancer, pk=pk)
    
    from django.utils import timezone
    from datetime import timedelta
    from django.db.models import Sum
    
    # Данные за последние 6 месяцев
    now = timezone.now()
    labels = []
    hours_data = []
    earnings_data = []
    
    for i in range(5, -1, -1):
        month = now - timedelta(days=30*i)
        month_start = month.replace(day=1)
        
        if i == 0:
            month_end = now
        else:
            next_month = (month + timedelta(days=32)).replace(day=1)
            month_end = next_month - timedelta(days=1)
        
        month_entries = TimeEntry.objects.filter(
            freelancer=freelancer,
            work_date__gte=month_start.date(),
            work_date__lte=month_end.date()
        )
        
        month_hours = month_entries.aggregate(total=Sum('hours_worked'))['total'] or 0
        month_earnings = month_hours * freelancer.hourly_rate
        
        labels.append(month.strftime('%B %Y'))
        hours_data.append(float(month_hours))
        earnings_data.append(float(month_earnings))
    
    data = {
        'labels': labels,
        'hours': hours_data,
        'earnings': earnings_data,
    }
    
    return JsonResponse(data)