from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone
from apps.freelancers.models import Freelancer
from apps.projects.models import Project
from apps.tasks.models import Task


class TimeEntry(models.Model):
    """
    Модель учета рабочего времени
    """
    class Status(models.TextChoices):
        DRAFT = 'draft', 'Черновик'
        SUBMITTED = 'submitted', 'Отправлено'
        APPROVED = 'approved', 'Утверждено'
        REJECTED = 'rejected', 'Отклонено'

    # Основная информация
    freelancer = models.ForeignKey(
        Freelancer,
        on_delete=models.CASCADE,
        related_name='time_entries',
        verbose_name='Фрилансер'
    )
    
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='time_entries',
        verbose_name='Задача'
    )
    
    # Время
    work_date = models.DateField(
        verbose_name='Дата работы',
        db_index=True
    )
    
    hours_worked = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        validators=[MinValueValidator(0.5), MaxValueValidator(24)],
        verbose_name='Отработано часов'
    )
    
    # Описание
    description = models.TextField(
        verbose_name='Описание работы'
    )
    
    # Статус
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.DRAFT,
        verbose_name='Статус',
        db_index=True
    )
    
    # Метаданные
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания записи'
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата обновления'
    )
    
    class Meta:
        verbose_name = 'Запись времени'
        verbose_name_plural = 'Записи времени'
        ordering = ['-work_date', '-created_at']
        indexes = [
            models.Index(fields=['freelancer', 'work_date']),
            models.Index(fields=['task', 'status']),
        ]
    
    def __str__(self):
        return f"{self.freelancer.get_full_name()} - {self.work_date} - {self.hours_worked}ч"
    
    def get_cost(self):
        """Возвращает стоимость работы"""
        return self.hours_worked * self.freelancer.hourly_rate
    
    def clean(self):
        """Валидация данных"""
        # Проверка на будущие даты
        if self.work_date and self.work_date > timezone.now().date():
            raise ValidationError('Нельзя добавлять записи на будущие даты!')
        
        # Проверка суммарного времени за день (не более 24 часов)
        if self.pk:  # При редактировании
            qs = TimeEntry.objects.filter(
                freelancer=self.freelancer,
                work_date=self.work_date
            ).exclude(pk=self.pk)
        else:  # При создании
            qs = TimeEntry.objects.filter(
                freelancer=self.freelancer,
                work_date=self.work_date
            )
        
        total_hours = sum([entry.hours_worked for entry in qs])
        if total_hours + self.hours_worked > 24:
            raise ValidationError(
                f'Суммарное количество часов за день не может превышать 24. '
                f'Уже учтено: {total_hours}ч'
            )
    
    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)