from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy
from django.db.models import Q, Sum, Count
from django.http import JsonResponse

from .models import Task, TaskComment
from .forms import TaskForm, TaskCommentForm, TaskStatusForm
from apps.projects.models import Project
from apps.freelancers.models import Freelancer


class TaskListView(LoginRequiredMixin, ListView):
    """Список всех задач (для менеджера)"""
    model = Task
    template_name = 'tasks/task_list.html'
    context_object_name = 'tasks'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = Task.objects.all().select_related(
            'project'
        ).prefetch_related(
            'assigned_to'
        ).order_by('-created_at')
        
        # Фильтрация по проекту
        project_id = self.request.GET.get('project')
        if project_id:
            queryset = queryset.filter(project_id=project_id)
        
        # Фильтрация по статусу
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Фильтрация по приоритету
        priority = self.request.GET.get('priority')
        if priority:
            queryset = queryset.filter(priority=priority)
        
        # Фильтрация по исполнителю
        freelancer_id = self.request.GET.get('freelancer')
        if freelancer_id:
            queryset = queryset.filter(assigned_to__id=freelancer_id)
        
        # Поиск по названию и описанию
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(task_name__icontains=search) |
                Q(description__icontains=search)
            )
        
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Все задачи'
        
        # Для фильтров
        context['projects'] = Project.objects.filter(status__in=['planning', 'in_progress'])
        context['freelancers'] = Freelancer.objects.filter(status='active')
        context['status_choices'] = Task.Status.choices
        context['priority_choices'] = Task.Priority.choices
        
        # Текущие параметры фильтрации
        context['current_project'] = self.request.GET.get('project', '')
        context['current_status'] = self.request.GET.get('status', '')
        context['current_priority'] = self.request.GET.get('priority', '')
        context['current_freelancer'] = self.request.GET.get('freelancer', '')
        context['search_query'] = self.request.GET.get('search', '')
        
        # Статистика
        context['total_tasks'] = Task.objects.count()
        context['todo_tasks'] = Task.objects.filter(status='todo').count()
        context['in_progress_tasks'] = Task.objects.filter(status='in_progress').count()
        context['completed_tasks'] = Task.objects.filter(status='completed').count()
        
        return context


class TaskDetailView(LoginRequiredMixin, DetailView):
    """Детальная страница задачи"""
    model = Task
    template_name = 'tasks/task_detail.html'
    context_object_name = 'task'
    
    def get_queryset(self):
        return Task.objects.select_related(
            'project'
        ).prefetch_related(
            'assigned_to',
            'comments',
            'comments__author',
            'time_entries'
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        task = self.object
        
        context['title'] = f'Задача: {task.task_name}'
        context['comments'] = task.comments.all().select_related('author__user')
        context['time_entries'] = task.time_entries.all().select_related('freelancer__user')
        context['total_hours'] = task.get_total_hours()
        context['total_cost'] = task.get_total_cost()
        context['progress'] = task.get_progress()
        
        # Форма для комментария
        if self.request.user.is_authenticated:
            context['comment_form'] = TaskCommentForm()
        
        # Форма для изменения статуса (для менеджеров и исполнителей)
        if self.request.user.role in ['chief_project_manager'] or \
           (self.request.user.role == 'freelancer' and 
            hasattr(self.request.user, 'freelancer_profile') and
            self.request.user.freelancer_profile in task.assigned_to.all()):
            context['status_form'] = TaskStatusForm(instance=task)
        
        return context


class TaskCreateView(LoginRequiredMixin, CreateView):
    """Создание задачи"""
    model = Task
    form_class = TaskForm
    template_name = 'tasks/task_form.html'
    
    def get_success_url(self):
        return reverse_lazy('tasks:detail', kwargs={'pk': self.object.pk})
    
    def get_initial(self):
        initial = super().get_initial()
        # Если передан project_id в GET параметрах, предзаполняем поле проекта
        project_id = self.request.GET.get('project')
        if project_id:
            try:
                initial['project'] = Project.objects.get(pk=project_id)
            except Project.DoesNotExist:
                pass
        return initial
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Создание задачи'
        context['button_text'] = 'Создать задачу'
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Задача успешно создана!')
        return super().form_valid(form)


class TaskUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование задачи"""
    model = Task
    form_class = TaskForm
    template_name = 'tasks/task_form.html'
    
    def get_success_url(self):
        return reverse_lazy('tasks:detail', kwargs={'pk': self.object.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Редактирование: {self.object.task_name}'
        context['button_text'] = 'Сохранить изменения'
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Задача успешно обновлена!')
        return super().form_valid(form)


class TaskDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление задачи"""
    model = Task
    template_name = 'tasks/task_confirm_delete.html'
    success_url = reverse_lazy('tasks:list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Удаление задачи: {self.object.task_name}'
        return context
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Задача успешно удалена')
        return super().delete(request, *args, **kwargs)


class MyTasksView(LoginRequiredMixin, ListView):
    """Задачи текущего фрилансера"""
    model = Task
    template_name = 'tasks/my_tasks.html'
    context_object_name = 'tasks'
    paginate_by = 20
    
    def get_queryset(self):
        # Получаем профиль фрилансера для текущего пользователя
        try:
            freelancer = Freelancer.objects.get(user=self.request.user)
            # Фильтруем задачи, где назначен этот фрилансер
            return Task.objects.filter(
                assigned_to=freelancer
            ).select_related('project').order_by('deadline', '-priority')
        except Freelancer.DoesNotExist:
            # Если профиля нет, возвращаем пустой queryset
            return Task.objects.none()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Мои задачи'
        
        # Добавляем статистику
        try:
            freelancer = Freelancer.objects.get(user=self.request.user)
            
            # Группируем задачи по статусам
            context['todo_tasks'] = Task.objects.filter(
                assigned_to=freelancer, 
                status='todo'
            ).select_related('project')
            
            context['in_progress_tasks'] = Task.objects.filter(
                assigned_to=freelancer, 
                status='in_progress'
            ).select_related('project')
            
            context['review_tasks'] = Task.objects.filter(
                assigned_to=freelancer, 
                status='review'
            ).select_related('project')
            
            context['completed_tasks'] = Task.objects.filter(
                assigned_to=freelancer, 
                status='completed'
            ).select_related('project')
            
            # Статистика
            context['total_tasks'] = Task.objects.filter(assigned_to=freelancer).count()
            context['completed_count'] = context['completed_tasks'].count()
            context['in_progress_count'] = context['in_progress_tasks'].count()
            
        except Freelancer.DoesNotExist:
            context['todo_tasks'] = []
            context['in_progress_tasks'] = []
            context['review_tasks'] = []
            context['completed_tasks'] = []
            context['total_tasks'] = 0
            context['completed_count'] = 0
            context['in_progress_count'] = 0
        
        return context


@login_required
def update_task_status(request, pk):
    """Обновление статуса задачи (AJAX)"""
    task = get_object_or_404(Task, pk=pk)
    
    # Проверка прав
    if request.user.role == 'freelancer':
        try:
            freelancer = Freelancer.objects.get(user=request.user)
            if freelancer not in task.assigned_to.all():
                messages.error(request, 'У вас нет прав для изменения этой задачи')
                return redirect('tasks:detail', pk=pk)
        except Freelancer.DoesNotExist:
            messages.error(request, 'Профиль фрилансера не найден')
            return redirect('tasks:detail', pk=pk)
    elif request.user.role not in ['chief_project_manager']:
        messages.error(request, 'У вас нет прав для изменения статуса задачи')
        return redirect('tasks:detail', pk=pk)
    
    if request.method == 'POST':
        form = TaskStatusForm(request.POST, instance=task)
        if form.is_valid():
            form.save()
            
            # Если задача завершена, устанавливаем дату завершения
            if task.status == 'completed' and not task.completed_date:
                task.completed_date = timezone.now().date()
                task.save()
            
            messages.success(request, 'Статус задачи обновлен')
            
            # Если AJAX запрос, возвращаем JSON
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': True,
                    'status': task.get_status_display(),
                    'status_class': task.status
                })
        else:
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'success': False, 'errors': form.errors}, status=400)
    
    return redirect('tasks:detail', pk=pk)


@login_required
def add_task_comment(request, pk):
    """Добавление комментария к задаче"""
    task = get_object_or_404(Task, pk=pk)
    
    if request.method == 'POST':
        form = TaskCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.task = task
            
            # Устанавливаем автора
            if request.user.role == 'freelancer':
                try:
                    freelancer = Freelancer.objects.get(user=request.user)
                    comment.author = freelancer
                except Freelancer.DoesNotExist:
                    messages.error(request, 'Профиль фрилансера не найден')
                    return redirect('tasks:detail', pk=pk)
            else:
                # Для менеджеров и бухгалтеров можно создать системного автора или None
                comment.author = None
            
            comment.save()
            messages.success(request, 'Комментарий добавлен')
    
    return redirect('tasks:detail', pk=pk)