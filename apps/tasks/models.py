from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from apps.projects.models import Project
from apps.freelancers.models import Freelancer


class Task(models.Model):
    """
    Модель задачи
    Соответствует таблице tasks из курсовой работы
    """
    class Status(models.TextChoices):
        TODO = 'todo', 'К выполнению'
        IN_PROGRESS = 'in_progress', 'В работе'
        REVIEW = 'review', 'На проверке'
        COMPLETED = 'completed', 'Завершена'
        CANCELLED = 'cancelled', 'Отменена'

    class Priority(models.TextChoices):
        LOW = 'low', 'Низкий'
        MEDIUM = 'medium', 'Средний'
        HIGH = 'high', 'Высокий'
        URGENT = 'urgent', 'Срочно'

    # Основная информация
    task_name = models.CharField(
        max_length=200,
        verbose_name='Название задачи',
        db_index=True
    )
    
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='tasks',
        verbose_name='Проект'
    )
    
    description = models.TextField(
        blank=True,
        verbose_name='Описание'
    )
    
    # Исполнители
    assigned_to = models.ManyToManyField(
        Freelancer,
        related_name='tasks',
        verbose_name='Исполнители'
    )
    
    # Стоимость и оценка
    estimated_hours = models.DecimalField(
        max_digits=8,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Оценка (часов)'
    )
    
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Стоимость (руб)'
    )
    
    # Даты
    created_date = models.DateField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )
    
    start_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='Дата начала'
    )
    
    deadline = models.DateField(
        verbose_name='Дедлайн'
    )
    
    completed_date = models.DateField(
        null=True,
        blank=True,
        verbose_name='Дата завершения'
    )
    
    # Статус и приоритет
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.TODO,
        verbose_name='Статус',
        db_index=True
    )
    
    priority = models.CharField(
        max_length=20,
        choices=Priority.choices,
        default=Priority.MEDIUM,
        verbose_name='Приоритет'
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
        verbose_name = 'Задача'
        verbose_name_plural = 'Задачи'
        ordering = ['-priority', 'deadline']
        indexes = [
            models.Index(fields=['project', 'status']),
            models.Index(fields=['deadline', 'status']),
        ]
    
    def __str__(self):
        return f"{self.task_name} ({self.project.project_name})"
    
    def get_total_hours(self):
        """Возвращает общее количество отработанных часов по задаче"""
        from apps.timetracking.models import TimeEntry
        from django.db.models import Sum
        
        total = TimeEntry.objects.filter(
            task=self
        ).aggregate(Sum('hours_worked'))['hours_worked__sum']
        
        return total or 0
    
    def get_total_cost(self):
        """Возвращает общую стоимость задачи на основе отработанного времени"""
        from apps.timetracking.models import TimeEntry
        from django.db.models import Sum, F
        
        total = TimeEntry.objects.filter(
            task=self
        ).aggregate(
            total=Sum(F('hours_worked') * F('freelancer__hourly_rate'))
        )['total']
        
        return total or 0
    
    def is_overdue(self):
        """Проверяет, просрочена ли задача"""
        if self.status == self.Status.COMPLETED:
            return False
        return self.deadline < timezone.now().date()
    
    def get_progress(self):
        """Возвращает прогресс задачи (на основе часов)"""
        if self.estimated_hours == 0:
            return 0
        
        actual_hours = self.get_total_hours()
        progress = (actual_hours / self.estimated_hours) * 100
        return min(int(progress), 100)


class TaskComment(models.Model):
    """
    Комментарии к задаче
    """
    task = models.ForeignKey(
        Task,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name='Задача'
    )
    
    author = models.ForeignKey(
        Freelancer,
        on_delete=models.SET_NULL,
        null=True,
        verbose_name='Автор'
    )
    
    text = models.TextField(
        verbose_name='Комментарий'
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )
    
    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Комментарий к {self.task.task_name}"