from django import forms
from django.core.exceptions import ValidationError
from .models import Freelancer, Specialization, PortfolioItem, FreelancerReview
from apps.accounts.models import User  # Добавляем импорт User


class FreelancerForm(forms.ModelForm):
    """Форма для создания/редактирования фрилансера"""
    
    # Добавляем поля для связанного пользователя
    username = forms.CharField(
        max_length=150,
        required=True,
        label='Имя пользователя',
        help_text='Обязательное поле. Не более 150 символов. Только буквы, цифры и @/./+/-/_.'
    )
    first_name = forms.CharField(max_length=150, required=True, label='Имя')
    last_name = forms.CharField(max_length=150, required=True, label='Фамилия')
    email = forms.EmailField(required=True, label='Email')
    password = forms.CharField(
        widget=forms.PasswordInput,
        required=False,
        label='Пароль',
        help_text='Оставьте пустым, чтобы не менять пароль'
    )
    
    class Meta:
        model = Freelancer
        fields = [
            'phone', 'avatar', 'specializations', 'hourly_rate',
            'experience_years', 'portfolio_url', 'github_url', 'linkedin_url',
            'status', 'bio', 'skills', 'rating'
        ]
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 4}),
            'skills': forms.Textarea(attrs={'rows': 3, 'placeholder': 'Python, Django, JavaScript, ...'}),
        }
    
    def __init__(self, *args, **kwargs):
        self.instance = kwargs.get('instance', None)
        super().__init__(*args, **kwargs)
        
        # Если редактируем существующего фрилансера, заполняем поля пользователя
        if self.instance and self.instance.pk and self.instance.user:
            self.fields['username'].initial = self.instance.user.username
            self.fields['first_name'].initial = self.instance.user.first_name
            self.fields['last_name'].initial = self.instance.user.last_name
            self.fields['email'].initial = self.instance.user.email
            self.fields['password'].required = False
            self.fields['password'].help_text = 'Оставьте пустым, чтобы не менять пароль'
    
    def clean_username(self):
        """Валидация уникальности username"""
        username = self.cleaned_data['username']
        
        # Проверяем, существует ли пользователь с таким username
        users = User.objects.filter(username=username)
        
        # Если редактируем существующего фрилансера, исключаем его из проверки
        if self.instance and self.instance.pk and self.instance.user:
            users = users.exclude(pk=self.instance.user.pk)
        
        if users.exists():
            raise ValidationError('Пользователь с таким именем уже существует.')
        
        return username
    
    def clean_email(self):
        """Валидация уникальности email"""
        email = self.cleaned_data['email']
        
        # Проверяем, существует ли пользователь с таким email
        users = User.objects.filter(email=email)
        
        # Если редактируем существующего фрилансера, исключаем его из проверки
        if self.instance and self.instance.pk and self.instance.user:
            users = users.exclude(pk=self.instance.user.pk)
        
        if users.exists():
            raise ValidationError('Пользователь с таким email уже существует.')
        
        return email
    
    def save(self, commit=True):
        """Сохранение фрилансера и связанного пользователя"""
        freelancer = super().save(commit=False)
        
        # Создаем или обновляем пользователя
        if freelancer.pk and freelancer.user:
            # Обновляем существующего пользователя
            user = freelancer.user
            user.username = self.cleaned_data['username']
            user.first_name = self.cleaned_data['first_name']
            user.last_name = self.cleaned_data['last_name']
            user.email = self.cleaned_data['email']
            
            # Обновляем пароль, если он был указан
            password = self.cleaned_data.get('password')
            if password:
                user.set_password(password)
            
            if commit:
                user.save()
        else:
            # Создаем нового пользователя
            user = User.objects.create_user(
                username=self.cleaned_data['username'],
                email=self.cleaned_data['email'],
                password=self.cleaned_data['password'] or User.objects.make_random_password(),
                first_name=self.cleaned_data['first_name'],
                last_name=self.cleaned_data['last_name'],
                role='freelancer'  # Устанавливаем роль фрилансера
            )
            freelancer.user = user
        
        if commit:
            freelancer.save()
            self.save_m2m()  # Сохраняем many-to-many связи (specializations)
        
        return freelancer


class FreelancerFilterForm(forms.Form):
    """Форма для фильтрации списка фрилансеров"""
    
    specialization = forms.ModelChoiceField(
        queryset=Specialization.objects.all(),
        required=False,
        label='Специализация',
        empty_label='Все специализации'
    )
    
    status = forms.ChoiceField(
        choices=[('', 'Все статусы')] + Freelancer.Status.choices,
        required=False,
        label='Статус'
    )
    
    RATE_CHOICES = [
        ('', 'Все ставки'),
        ('0-1000', 'До 1000 ₽/час'),
        ('1000-2000', '1000 - 2000 ₽/час'),
        ('2000-3000', '2000 - 3000 ₽/час'),
        ('3000-5000', '3000 - 5000 ₽/час'),
        ('5000+', 'Более 5000 ₽/час'),
    ]
    
    rate_range = forms.ChoiceField(
        choices=RATE_CHOICES,
        required=False,
        label='Ставка'
    )
    
    search = forms.CharField(
        max_length=100,
        required=False,
        label='Поиск',
        widget=forms.TextInput(attrs={'placeholder': 'Имя, email, навыки...'})
    )
    
    SORT_CHOICES = [
        ('-rating', 'По рейтингу (убывание)'),
        ('rating', 'По рейтингу (возрастание)'),
        ('-hourly_rate', 'По ставке (убывание)'),
        ('hourly_rate', 'По ставке (возрастание)'),
        ('user__last_name', 'По фамилии (А-Я)'),
        ('-user__last_name', 'По фамилии (Я-А)'),
        ('-created_at', 'Новые'),
        ('created_at', 'Старые'),
    ]
    
    sort_by = forms.ChoiceField(
        choices=SORT_CHOICES,
        required=False,
        label='Сортировка'
    )


class PortfolioItemForm(forms.ModelForm):
    """Форма для элементов портфолио"""
    
    class Meta:
        model = PortfolioItem
        fields = ['title', 'description', 'image', 'url']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
        }


class FreelancerReviewForm(forms.ModelForm):
    """Форма для отзывов о фрилансере"""
    
    class Meta:
        model = FreelancerReview
        fields = ['rating', 'comment', 'project']
        widgets = {
            'comment': forms.Textarea(attrs={'rows': 4}),
        }