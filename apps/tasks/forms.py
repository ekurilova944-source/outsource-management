from django import forms
from .models import Task, TaskComment
from apps.projects.models import Project
from apps.freelancers.models import Freelancer


class TaskForm(forms.ModelForm):
    """Форма для создания и редактирования задач"""
    
    class Meta:
        model = Task
        fields = [
            'task_name', 'project', 'description', 'assigned_to',
            'estimated_hours', 'price', 'deadline', 'priority', 'status'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'deadline': forms.DateInput(attrs={'type': 'date'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Фильтруем проекты - только активные
        self.fields['project'].queryset = Project.objects.filter(
            status__in=['planning', 'in_progress']
        )
        
        # Фильтруем фрилансеров - только активные
        self.fields['assigned_to'].queryset = Freelancer.objects.filter(
            status='active'
        ).select_related('user')
        
        # Если задача уже создана, показываем только актуальные поля
        if self.instance.pk:
            self.fields['project'].disabled = True
    
    def clean(self):
        cleaned_data = super().clean()
        deadline = cleaned_data.get('deadline')
        project = cleaned_data.get('project')
        
        # Валидация: дедлайн задачи не может быть позже дедлайна проекта
        if deadline and project and project.deadline and deadline > project.deadline:
            raise forms.ValidationError(
                f'Дедлайн задачи не может быть позже дедлайна проекта ({project.deadline})'
            )
        
        return cleaned_data


class TaskCommentForm(forms.ModelForm):
    """Форма для комментариев к задаче"""
    
    class Meta:
        model = TaskComment
        fields = ['text']
        widgets = {
            'text': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Введите комментарий...'}),
        }
        labels = {
            'text': 'Комментарий',
        }


class TaskStatusForm(forms.ModelForm):
    """Форма для изменения статуса задачи"""
    
    class Meta:
        model = Task
        fields = ['status']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-select'}),
        }