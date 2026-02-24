from django import forms
from .models import Project
from apps.clients.models import Client
from apps.freelancers.models import Freelancer


class ProjectForm(forms.ModelForm):
    """Форма для создания и редактирования проектов"""
    
    class Meta:
        model = Project
        fields = [
            'project_name', 'client', 'description', 'budget',
            'start_date', 'deadline', 'status', 'project_manager'
        ]
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'start_date': forms.DateInput(attrs={'type': 'date'}),
            'deadline': forms.DateInput(attrs={'type': 'date'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Фильтруем клиентов - только активные
        self.fields['client'].queryset = Client.objects.filter(is_active=True)
        
        # Фильтруем менеджеров - только фрилансеры, которые могут быть менеджерами
        # Здесь можно добавить логику, например, по специализации
        self.fields['project_manager'].queryset = Freelancer.objects.filter(
            status='active'
        ).select_related('user')
        
        # Добавляем пустые значения для необязательных полей
        self.fields['project_manager'].empty_label = "Не назначен"
    
    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        deadline = cleaned_data.get('deadline')
        
        # Валидация: дедлайн не может быть раньше даты начала
        if start_date and deadline and deadline < start_date:
            raise forms.ValidationError('Дедлайн не может быть раньше даты начала!')
        
        return cleaned_data