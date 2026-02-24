# apps/accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    """Расширенная модель пользователя"""
    
    ROLE_CHOICES = [
        ('chief_project_manager', 'Ведущий менеджер проектов'),
        ('accountant', 'Бухгалтер'),
        ('freelancer', 'Фрилансер'),
    ]
    
    role = models.CharField(
        max_length=30,
        choices=ROLE_CHOICES,
        default='freelancer',
        verbose_name='Роль'
    )
    
    # Дополнительные поля
    phone = models.CharField(max_length=20, blank=True, verbose_name='Телефон')
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'


# Если вам нужна модель Profile, раскомментируйте этот код:
"""
class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    avatar = models.ImageField(upload_to='avatars/', blank=True, null=True)
    bio = models.TextField(max_length=500, blank=True)
    telegram = models.CharField(max_length=100, blank=True)
    
    def __str__(self):
        return f"Профиль {self.user.username}"
"""

class TimeStampedModel(models.Model):
    """
    Абстрактная базовая модель, добавляющая поля created_at и updated_at.
    """
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)

    class Meta:
        abstract = True