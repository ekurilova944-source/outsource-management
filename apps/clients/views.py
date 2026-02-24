from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q, Count, Sum
from django.http import JsonResponse
from django.views.decorators.http import require_POST

from apps.accounts.decorators import role_required
from .models import Client
from .forms import ClientForm, ClientSearchForm


@login_required
@role_required('chief_project_manager', 'accountant')
def client_list(request):
    """
    Список всех клиентов с фильтрацией и поиском
    Доступно: менеджеры (полный доступ), бухгалтеры (только просмотр)
    """
    # Получаем всех клиентов
    clients = Client.objects.all()
    
    # Обработка формы поиска и фильтрации
    search_form = ClientSearchForm(request.GET)
    
    if search_form.is_valid():
        search_query = search_form.cleaned_data.get('search')
        is_active = search_form.cleaned_data.get('is_active')
        has_projects = search_form.cleaned_data.get('has_projects')
        
        # Поиск по тексту
        if search_query:
            clients = clients.filter(
                Q(company_name__icontains=search_query) |
                Q(contact_person__icontains=search_query) |
                Q(email__icontains=search_query) |
                Q(phone__icontains=search_query)
            )
        
        # Фильтр по статусу активности
        if is_active == 'active':
            clients = clients.filter(is_active=True)
        elif is_active == 'inactive':
            clients = clients.filter(is_active=False)
        
        # Фильтр по наличию проектов
        if has_projects == 'yes':
            clients = clients.annotate(project_count=Count('projects')).filter(project_count__gt=0)
        elif has_projects == 'no':
            clients = clients.annotate(project_count=Count('projects')).filter(project_count=0)
    
    # Аннотируем клиентов количеством проектов и суммой платежей
    clients = clients.annotate(
        projects_count=Count('projects', distinct=True),
        total_payments=Sum('projects__payments__amount')
    )
    
    # Пагинация
    paginator = Paginator(clients, 10)  # 10 клиентов на страницу
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'page_obj': page_obj,
        'search_form': search_form,
        'is_manager': request.user.role == 'chief_project_manager',
        'is_accountant': request.user.role == 'accountant',
    }
    
    return render(request, 'clients/client_list.html', context)


@login_required
@role_required('chief_project_manager', 'accountant')
def client_detail(request, pk):
    """
    Детальная страница клиента
    Показывает информацию о клиенте, его проекты и платежи
    """
    client = get_object_or_404(Client, pk=pk)
    
    # Получаем проекты клиента
    projects = client.projects.all().annotate(
        tasks_count=Count('tasks'),
        payments_sum=Sum('payments__amount')
    ).order_by('-created_at')
    
    # Получаем платежи по проектам клиента
    payments = []
    for project in projects:
        for payment in project.payments.all():
            payments.append(payment)
    
    context = {
        'client': client,
        'projects': projects,
        'payments': payments,
        'is_manager': request.user.role == 'chief_project_manager',
        'is_accountant': request.user.role == 'accountant',
    }
    
    return render(request, 'clients/client_detail.html', context)


@login_required
@role_required('chief_project_manager')
def client_create(request):
    """Создание нового клиента"""
    
    if request.method == 'POST':
        form = ClientForm(request.POST)
        if form.is_valid():
            client = form.save()
            messages.success(request, f'Клиент "{client.company_name}" успешно создан!')
            return redirect('clients:client_detail', pk=client.pk)
    else:
        form = ClientForm()
    
    context = {
        'form': form,
        'title': 'Создание нового клиента',
        'button_text': 'Создать клиента',
    }
    
    return render(request, 'clients/client_form.html', context)


@login_required
@role_required('chief_project_manager')
def client_update(request, pk):
    """Редактирование клиента"""
    
    client = get_object_or_404(Client, pk=pk)
    
    if request.method == 'POST':
        form = ClientForm(request.POST, instance=client)
        if form.is_valid():
            updated_client = form.save()
            messages.success(request, f'Клиент "{updated_client.company_name}" успешно обновлен!')
            return redirect('clients:client_detail', pk=updated_client.pk)
    else:
        form = ClientForm(instance=client)
    
    context = {
        'form': form,
        'client': client,
        'title': f'Редактирование клиента: {client.company_name}',
        'button_text': 'Сохранить изменения',
    }
    
    return render(request, 'clients/client_form.html', context)


@login_required
@role_required('chief_project_manager')
@require_POST
def client_delete(request, pk):
    """
    Мягкое удаление клиента (архивация)
    Вместо физического удаления устанавливаем is_active=False
    """
    client = get_object_or_404(Client, pk=pk)
    
    client.is_active = False
    client.save()
    
    messages.success(request, f'Клиент "{client.company_name}" перемещен в архив.')
    
    next_url = request.POST.get('next', 'clients:client_list')
    return redirect(next_url)


@login_required
@role_required('chief_project_manager')
@require_POST
def client_restore(request, pk):
    """Восстановление клиента из архива"""
    
    client = get_object_or_404(Client, pk=pk)
    
    client.is_active = True
    client.save()
    
    messages.success(request, f'Клиент "{client.company_name}" восстановлен из архива!')
    
    return redirect('clients:client_detail', pk=client.pk)