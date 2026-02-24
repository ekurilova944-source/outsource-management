from django.shortcuts import render, get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required  # Добавляем этот импорт
from django.contrib import messages
from django.db.models import Q, Sum, F, Count
from django.db import models
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.utils import timezone

from .models import Project
from .forms import ProjectForm
from apps.clients.models import Client
from apps.tasks.models import Task
from apps.payments.models import Payment
from apps.freelancers.models import Freelancer
from apps.timetracking.models import TimeEntry  # Добавляем для учета времени


class ProjectListView(LoginRequiredMixin, ListView):
    """Список проектов с фильтрацией"""
    model = Project
    template_name = 'projects/project_list.html'
    context_object_name = 'projects'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset()
        
        # Оптимизация запросов
        queryset = queryset.select_related('client').prefetch_related(
            'tasks', 'payments'
        )
        
        # Фильтрация по статусу
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Фильтрация по клиенту
        client = self.request.GET.get('client')
        if client:
            queryset = queryset.filter(client_id=client)
        
        # Поиск по названию
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(project_name__icontains=search) |
                Q(client__company_name__icontains=search)
            )
        
        # Аннотируем дополнительными полями
        return queryset.annotate(
            tasks_count=Count('tasks', distinct=True),
            completed_tasks_count=Count('tasks', filter=Q(tasks__status='completed'), distinct=True),
            total_paid=Sum('payments__amount'),
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Для фильтров
        context['status_choices'] = Project.Status.choices
        context['clients'] = Client.objects.filter(is_active=True)
        
        # Текущие параметры фильтрации
        context['current_status'] = self.request.GET.get('status', '')
        context['current_client'] = self.request.GET.get('client', '')
        context['search_query'] = self.request.GET.get('search', '')
        
        # Статистика
        context['total_projects'] = Project.objects.count()
        context['active_projects'] = Project.objects.filter(status='in_progress').count()
        context['completed_projects'] = Project.objects.filter(status='completed').count()
        
        return context


class ProjectDetailView(LoginRequiredMixin, DetailView):
    """Детальная страница проекта с табами"""
    model = Project
    template_name = 'projects/project_detail.html'
    context_object_name = 'project'

    def get_queryset(self):
        # Оптимизация запросов
        return Project.objects.select_related('client').prefetch_related(
            'tasks',
            'tasks__assigned_to',
            'payments'
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        project = self.object
        
        # Получаем активный таб из GET параметров
        context['active_tab'] = self.request.GET.get('tab', 'tasks')
        
        # Данные для вкладки "Задачи"
        context['tasks'] = Task.objects.filter(project=project).select_related(
            'project'
        ).prefetch_related('assigned_to').order_by('deadline', '-priority')
        
        # Данные для вкладки "Финансы"
        context['payments'] = Payment.objects.filter(project=project).order_by('-payment_date')
        context['total_paid'] = project.get_total_paid()
        context['total_cost'] = project.get_total_cost()
        context['profit'] = project.get_profit()
        
        # Данные для вкладки "Команда"
        context['team'] = Freelancer.objects.filter(
            tasks__project=project
        ).distinct().annotate(
            total_hours=Sum('time_entries__hours_worked', 
                          filter=models.Q(time_entries__task__project=project))
        )
        
        # Данные для вкладки "Учет времени"
        context['time_entries'] = TimeEntry.objects.filter(
            task__project=project
        ).select_related('freelancer', 'task').order_by('-work_date')[:20]
        
        return context


class ProjectCreateView(LoginRequiredMixin, CreateView):
    """Создание нового проекта"""
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'
    
    def get_success_url(self):
        return reverse_lazy('projects:detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, 'Проект успешно создан!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Создание нового проекта'
        context['button_text'] = 'Создать проект'
        return context


class ProjectUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование проекта"""
    model = Project
    form_class = ProjectForm
    template_name = 'projects/project_form.html'

    def get_success_url(self):
        return reverse_lazy('projects:detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        messages.success(self.request, 'Проект успешно обновлен!')
        return super().form_valid(form)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Редактирование проекта: {self.object.project_name}'
        context['button_text'] = 'Сохранить изменения'
        return context


class ProjectDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление проекта"""
    model = Project
    success_url = reverse_lazy('projects:list')
    template_name = 'projects/project_confirm_delete.html'

    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Проект успешно удален!')
        return super().delete(request, *args, **kwargs)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Удаление проекта: {self.object.project_name}'
        return context


# AJAX представления для динамической загрузки табов
@login_required
def get_project_tasks(request, pk):
    """Возвращает HTML для вкладки задач"""
    project = get_object_or_404(Project, pk=pk)
    tasks = Task.objects.filter(project=project).select_related(
        'project'
    ).prefetch_related('assigned_to').order_by('deadline', '-priority')
    
    html = render_to_string('projects/tabs/tasks_tab.html', {
        'tasks': tasks, 
        'project': project
    })
    
    return JsonResponse({'html': html})


@login_required
def get_project_payments(request, pk):
    """Возвращает HTML для вкладки финансов"""
    project = get_object_or_404(Project, pk=pk)
    payments = Payment.objects.filter(project=project).order_by('-payment_date')
    
    html = render_to_string('projects/tabs/finances_tab.html', {
        'payments': payments,
        'project': project,
        'total_paid': project.get_total_paid(),
        'total_cost': project.get_total_cost(),
        'profit': project.get_profit()
    })
    
    return JsonResponse({'html': html})


@login_required
def get_project_team(request, pk):
    """Возвращает HTML для вкладки команды"""
    project = get_object_or_404(Project, pk=pk)
    
    team = Freelancer.objects.filter(
        tasks__project=project
    ).distinct().annotate(
        total_hours=Sum('time_entries__hours_worked', 
                      filter=models.Q(time_entries__task__project=project))
    )
    
    html = render_to_string('projects/tabs/team_tab.html', {
        'team': team, 
        'project': project
    })
    
    return JsonResponse({'html': html})


@login_required
def get_project_timetracking(request, pk):
    """Возвращает HTML для вкладки учета времени"""
    project = get_object_or_404(Project, pk=pk)
    
    time_entries = TimeEntry.objects.filter(
        task__project=project
    ).select_related('freelancer', 'task').order_by('-work_date')[:50]
    
    # Статистика по дням
    daily_stats = TimeEntry.objects.filter(
        task__project=project
    ).values('work_date').annotate(
        total_hours=Sum('hours_worked'),
        entries_count=Count('id')
    ).order_by('-work_date')[:30]
    
    html = render_to_string('projects/tabs/timetracking_tab.html', {
        'time_entries': time_entries,
        'daily_stats': daily_stats,
        'project': project
    })
    
    return JsonResponse({'html': html})