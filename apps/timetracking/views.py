from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy
from django.db.models import Sum, Q, Avg
from django.utils import timezone
from django.http import JsonResponse

from apps.accounts.decorators import role_required  # Добавляем импорт декоратора
from .models import TimeEntry
from apps.tasks.models import Task
from apps.freelancers.models import Freelancer
from apps.projects.models import Project


class TimeEntryListView(LoginRequiredMixin, ListView):
    """Список всех записей времени (для менеджера)"""
    model = TimeEntry
    template_name = 'timetracking/timetracking_list.html'
    context_object_name = 'entries'
    paginate_by = 20
    
    def get_queryset(self):
        queryset = TimeEntry.objects.all().select_related(
            'freelancer__user', 'task', 'task__project'
        ).order_by('-work_date', '-created_at')
        
        # Фильтрация по дате
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        if start_date:
            queryset = queryset.filter(work_date__gte=start_date)
        if end_date:
            queryset = queryset.filter(work_date__lte=end_date)
            
        # Фильтрация по фрилансеру
        freelancer_id = self.request.GET.get('freelancer')
        if freelancer_id:
            queryset = queryset.filter(freelancer_id=freelancer_id)
            
        # Фильтрация по проекту
        project_id = self.request.GET.get('project')
        if project_id:
            queryset = queryset.filter(task__project_id=project_id)
            
        # Фильтрация по статусу
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
            
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Учет времени'
        
        # Общая статистика
        total_hours = self.get_queryset().aggregate(Sum('hours_worked'))['hours_worked__sum'] or 0
        context['total_hours'] = total_hours
        context['total_cost'] = sum(entry.get_cost() for entry in self.get_queryset())
        
        # Статистика по статусам
        context['draft_count'] = self.get_queryset().filter(status='draft').count()
        context['submitted_count'] = self.get_queryset().filter(status='submitted').count()
        context['approved_count'] = self.get_queryset().filter(status='approved').count()
        
        # Для фильтров
        context['freelancers'] = Freelancer.objects.filter(status='active').select_related('user')
        context['projects'] = Project.objects.filter(status__in=['planning', 'in_progress'])
        context['status_choices'] = TimeEntry.Status.choices
        
        # Текущие параметры фильтрации
        context['current_start_date'] = self.request.GET.get('start_date', '')
        context['current_end_date'] = self.request.GET.get('end_date', '')
        context['current_freelancer'] = self.request.GET.get('freelancer', '')
        context['current_project'] = self.request.GET.get('project', '')
        context['current_status'] = self.request.GET.get('status', '')
        
        return context


class TimeEntryDetailView(LoginRequiredMixin, DetailView):
    """Детальная страница записи времени"""
    model = TimeEntry
    template_name = 'timetracking/timetracking_detail.html'
    context_object_name = 'entry'
    
    def get_queryset(self):
        return TimeEntry.objects.select_related(
            'freelancer__user', 'task', 'task__project'
        )
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = f'Запись времени #{self.object.id}'
        context['cost'] = self.object.get_cost()
        return context


class TimeEntryCreateView(LoginRequiredMixin, CreateView):
    """Создание записи времени"""
    model = TimeEntry
    template_name = 'timetracking/timetracking_form.html'
    fields = ['freelancer', 'task', 'work_date', 'hours_worked', 'description', 'status']
    success_url = reverse_lazy('timetracking:list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Добавить запись времени'
        context['button_text'] = 'Создать запись'
        return context
    
    def get_form(self, form_class=None):
        form = super().get_form(form_class)
        # Фильтруем задачи, чтобы показывать только актуальные
        form.fields['task'].queryset = Task.objects.filter(
            status__in=['todo', 'in_progress', 'review']
        ).select_related('project')
        
        # Фильтруем фрилансеров
        form.fields['freelancer'].queryset = Freelancer.objects.filter(
            status='active'
        ).select_related('user')
        
        return form
    
    def form_valid(self, form):
        messages.success(self.request, 'Время успешно добавлено')
        return super().form_valid(form)


class TimeEntryUpdateView(LoginRequiredMixin, UpdateView):
    """Редактирование записи времени"""
    model = TimeEntry
    template_name = 'timetracking/timetracking_form.html'
    fields = ['freelancer', 'task', 'work_date', 'hours_worked', 'description', 'status']
    
    def get_success_url(self):
        return reverse_lazy('timetracking:detail', kwargs={'pk': self.object.pk})
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Редактирование записи'
        context['button_text'] = 'Сохранить изменения'
        return context
    
    def form_valid(self, form):
        messages.success(self.request, 'Запись успешно обновлена')
        return super().form_valid(form)


class TimeEntryDeleteView(LoginRequiredMixin, DeleteView):
    """Удаление записи времени"""
    model = TimeEntry
    template_name = 'timetracking/timetracking_confirm_delete.html'
    success_url = reverse_lazy('timetracking:list')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Удаление записи'
        return context
    
    def delete(self, request, *args, **kwargs):
        messages.success(request, 'Запись успешно удалена')
        return super().delete(request, *args, **kwargs)


class MyTimeEntriesView(LoginRequiredMixin, ListView):
    """Записи времени текущего фрилансера"""
    model = TimeEntry
    template_name = 'timetracking/my_time.html'
    context_object_name = 'entries'
    paginate_by = 15
    
    def get_queryset(self):
        # Получаем фрилансера для текущего пользователя
        try:
            freelancer = Freelancer.objects.get(user=self.request.user)
            queryset = TimeEntry.objects.filter(
                freelancer=freelancer
            ).select_related(
                'task', 'task__project'
            ).order_by('-work_date', '-created_at')
            
            # Фильтры
            status = self.request.GET.get('status')
            if status:
                queryset = queryset.filter(status=status)
                
            from_date = self.request.GET.get('from_date')
            if from_date:
                queryset = queryset.filter(work_date__gte=from_date)
                
            to_date = self.request.GET.get('to_date')
            if to_date:
                queryset = queryset.filter(work_date__lte=to_date)
                
            return queryset
            
        except Freelancer.DoesNotExist:
            return TimeEntry.objects.none()
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['title'] = 'Мой учет времени'
        
        # Статистика за текущий месяц
        today = timezone.now().date()
        first_day = today.replace(day=1)
        
        try:
            freelancer = Freelancer.objects.get(user=self.request.user)
            
            month_entries = TimeEntry.objects.filter(
                freelancer=freelancer,
                work_date__gte=first_day
            )
            total_hours = month_entries.aggregate(Sum('hours_worked'))['hours_worked__sum'] or 0
            context['month_hours'] = total_hours
            
            # Ожидаемый заработок
            context['estimated_earnings'] = total_hours * freelancer.hourly_rate
            
            # Статистика по статусам
            context['draft_count'] = month_entries.filter(status='draft').count()
            context['submitted_count'] = month_entries.filter(status='submitted').count()
            context['approved_count'] = month_entries.filter(status='approved').count()
            
            # Для фильтров
            context['status_choices'] = TimeEntry.Status.choices
            context['current_status'] = self.request.GET.get('status', '')
            context['from_date'] = self.request.GET.get('from_date', '')
            context['to_date'] = self.request.GET.get('to_date', '')
            
        except Freelancer.DoesNotExist:
            context['month_hours'] = 0
            context['estimated_earnings'] = 0
            context['draft_count'] = 0
            context['submitted_count'] = 0
            context['approved_count'] = 0
        
        return context


@login_required
def add_time_entry(request, task_id):
    """Быстрое добавление времени для задачи"""
    task = get_object_or_404(Task, pk=task_id)
    
    # Проверяем, что текущий пользователь назначен на эту задачу
    try:
        freelancer = Freelancer.objects.get(user=request.user)
        if freelancer not in task.assigned_to.all():
            messages.error(request, 'Вы не назначены на эту задачу')
            return redirect('timetracking:my_time')
    except Freelancer.DoesNotExist:
        messages.error(request, 'Профиль фрилансера не найден')
        return redirect('timetracking:my_time')
    
    if request.method == 'POST':
        hours = request.POST.get('hours')
        work_date = request.POST.get('work_date', timezone.now().date())
        description = request.POST.get('description')
        
        # Создаем запись
        try:
            TimeEntry.objects.create(
                freelancer=freelancer,
                task=task,
                work_date=work_date,
                hours_worked=hours,
                description=description,
                status='draft'
            )
            messages.success(request, 'Время успешно добавлено')
        except Exception as e:
            messages.error(request, f'Ошибка при добавлении времени: {e}')
        
        return redirect('timetracking:my_time')
    
    return render(request, 'timetracking/add_time_modal.html', {'task': task})


@login_required
@role_required('chief_project_manager')
def approve_time_entry(request, pk):
    """Утверждение записи времени (для менеджера)"""
    entry = get_object_or_404(TimeEntry, pk=pk)
    
    if request.method == 'POST':
        entry.status = 'approved'
        entry.save()
        messages.success(request, 'Запись утверждена')
        
        # Если AJAX запрос
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'status': 'approved'})
    
    return redirect('timetracking:detail', pk=pk)


@login_required
@role_required('chief_project_manager')
def reject_time_entry(request, pk):
    """Отклонение записи времени (для менеджера)"""
    entry = get_object_or_404(TimeEntry, pk=pk)
    
    if request.method == 'POST':
        entry.status = 'rejected'
        entry.save()
        messages.success(request, 'Запись отклонена')
        
        # Если AJAX запрос
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'success': True, 'status': 'rejected'})
    
    return redirect('timetracking:detail', pk=pk)


@login_required
def submit_time_entry(request, pk):
    """Отправка записи на утверждение (для фрилансера)"""
    entry = get_object_or_404(TimeEntry, pk=pk)
    
    # Проверяем, что это запись текущего фрилансера
    try:
        freelancer = Freelancer.objects.get(user=request.user)
        if entry.freelancer != freelancer:
            messages.error(request, 'Вы можете отправлять только свои записи')
            return redirect('timetracking:my_time')
    except Freelancer.DoesNotExist:
        messages.error(request, 'Профиль фрилансера не найден')
        return redirect('timetracking:my_time')
    
    if request.method == 'POST':
        entry.status = 'submitted'
        entry.save()
        messages.success(request, 'Запись отправлена на утверждение')
    
    return redirect('timetracking:my_time')


@login_required
def get_freelancer_tasks(request):
    """API для получения задач фрилансера (для форм)"""
    try:
        freelancer = Freelancer.objects.get(user=request.user)
        tasks = Task.objects.filter(
            assigned_to=freelancer,
            status__in=['todo', 'in_progress']
        ).values('id', 'task_name', 'project__project_name')
        
        return JsonResponse({'tasks': list(tasks)})
    except Freelancer.DoesNotExist:
        return JsonResponse({'tasks': []}, status=404)