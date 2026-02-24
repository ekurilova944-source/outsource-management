from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm, PasswordChangeForm
from django.utils.translation import gettext_lazy as _
from .models import User, Profile


class LoginForm(AuthenticationForm):
    """
    Форма входа в систему
    """
    username = forms.CharField(
        label=_('Имя пользователя или Email'),
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите имя пользователя или email'
        })
    )
    password = forms.CharField(
        label=_('Пароль'),
        widget=forms.PasswordInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите пароль'
        })
    )


class CustomUserCreationForm(UserCreationForm):
    """
    Форма регистрации нового пользователя (для админки)
    """
    class Meta:
        model = User
        fields = ('username', 'email', 'first_name', 'last_name', 'role')


class UserProfileForm(forms.ModelForm):
    """
    Форма редактирования профиля пользователя
    """
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'avatar')
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '+7 (999) 123-45-67'}),
            'avatar': forms.FileInput(attrs={'class': 'form-control'}),
        }


class ProfileExtendedForm(forms.ModelForm):
    """
    Форма для дополнительной информации профиля
    """
    class Meta:
        model = Profile
        fields = ('bio', 'telegram', 'hourly_rate', 'specialization', 'portfolio_url', 'department', 'position')
        widgets = {
            'bio': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'telegram': forms.TextInput(attrs={'class': 'form-control', 'placeholder': '@username'}),
            'hourly_rate': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'specialization': forms.TextInput(attrs={'class': 'form-control'}),
            'portfolio_url': forms.URLInput(attrs={'class': 'form-control'}),
            'department': forms.TextInput(attrs={'class': 'form-control'}),
            'position': forms.TextInput(attrs={'class': 'form-control'}),
        }


class CustomPasswordChangeForm(PasswordChangeForm):
    """
    Форма смены пароля с Bootstrap-стилями
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'