from django import forms
from .models import Client

class ClientForm(forms.ModelForm):
    """Форма создания/редактирования клиента"""
    
    class Meta:
        model = Client
        fields = [
            'company_name', 'contact_person', 'email', 'phone',
            'inn', 'kpp', 'legal_address', 'actual_address',
            'notes', 'is_active'
        ]
        widgets = {
            'company_name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'ООО "Ромашка"'
            }),
            'contact_person': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Иванов Иван Иванович'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'info@company.ru'
            }),
            'phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '+7 (999) 123-45-67'
            }),
            'inn': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '7701123456'
            }),
            'kpp': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '770101001'
            }),
            'legal_address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Юридический адрес'
            }),
            'actual_address': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Фактический адрес'
            }),
            'notes': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Дополнительные заметки о клиенте...'
            }),
            'is_active': forms.CheckboxInput(attrs={
                'class': 'form-check-input'
            }),
        }
        labels = {
            'company_name': 'Название компании *',
            'contact_person': 'Контактное лицо *',
            'email': 'Email *',
            'phone': 'Телефон *',
            'inn': 'ИНН',
            'kpp': 'КПП',
            'legal_address': 'Юридический адрес',
            'actual_address': 'Фактический адрес',
            'notes': 'Заметки',
            'is_active': 'Клиент активен',
        }

    def clean_inn(self):
        """Валидация ИНН"""
        inn = self.cleaned_data.get('inn')
        if inn and not inn.isdigit():
            raise forms.ValidationError("ИНН должен содержать только цифры")
        if inn and len(inn) not in [10, 12]:
            raise forms.ValidationError("ИНН должен содержать 10 или 12 цифр")
        return inn

    def clean_kpp(self):
        """Валидация КПП"""
        kpp = self.cleaned_data.get('kpp')
        if kpp and not kpp.isdigit():
            raise forms.ValidationError("КПП должен содержать только цифры")
        if kpp and len(kpp) != 9:
            raise forms.ValidationError("КПП должен содержать 9 цифр")
        return kpp


class ClientSearchForm(forms.Form):
    """Форма поиска и фильтрации клиентов"""
    
    search = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Поиск по названию, контактному лицу, email...'
        })
    )
    
    is_active = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'Все клиенты'),
            ('active', 'Только активные'),
            ('inactive', 'Архивные'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
    
    has_projects = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'Любые'),
            ('yes', 'С проектами'),
            ('no', 'Без проектов'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )