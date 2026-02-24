from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from apps.clients.models import Client
from apps.freelancers.models import Freelancer


class Project(models.Model):
    """
    Модель проекта
    Соответствует таблице projects из курсовой работы
    """
    class Status(models.TextChoices):
        PLANNING = 'planning', 'Планирование'
        IN_PROGRESS = 'in_progress', 'В работе'
        ON_HOLD = 'on_hold', 'Приостановлен'
        COMPLETED = 'completed', 'Завершен'
        CANCELLED = 'cancelled', 'Отменен'

    # Основная информация
    project_name = models.CharField(
        max_length=200,
        verbose_name='Название проекта',
        db_index=True
    )
    
    client = models.ForeignKey(
        Client,
        on_delete=models.PROTECT,
        related_name='projects',
        verbose_name='Клиент'
    )
    
    description = models.TextField(
        blank=True,
        verbose_name='Описание проекта'
    )
    
    # Бюджет и финансы
    budget = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Бюджет (руб)'
    )
    
    # Даты
    start_date = models.DateField(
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
    
    # Статус
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PLANNING,
        verbose_name='Статус',
        db_index=True
    )
    
    # Менеджер проекта (фрилансер, который управляет проектом)
    project_manager = models.ForeignKey(
        Freelancer,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='managed_projects',
        verbose_name='Менеджер проекта'
    )
    
    # Метаданные
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата создания'
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name='Дата обновления'
    )
    
    class Meta:
        verbose_name = 'Проект'
        verbose_name_plural = 'Проекты'
        ordering = ['-created_at']  # Добавьте эту строку
        indexes = [
            models.Index(fields=['status', 'deadline']),
            models.Index(fields=['client', 'status']),
        ]
    
    def __str__(self):
        return self.project_name
    
    def get_total_cost(self):
        """Возвращает фактические затраты по проекту"""
        from apps.timetracking.models import TimeEntry
        from django.db.models import Sum, F
        
        total = TimeEntry.objects.filter(
            task__project=self
        ).aggregate(
            total=Sum(F('hours_worked') * F('freelancer__hourly_rate'))
        )['total']
        
        return total or 0
    
    def get_total_paid(self):
        """Возвращает сумму оплат по проекту"""
        from apps.payments.models import Payment
        from django.db.models import Sum
        
        total = Payment.objects.filter(
            project=self
        ).aggregate(Sum('amount'))['amount__sum']
        
        return total or 0
    
    def get_profit(self):
        """Возвращает прибыль по проекту"""
        return self.get_total_paid() - self.get_total_cost()
    
    def is_overdue(self):
        """Проверяет, просрочен ли проект"""
        if self.status in [self.Status.COMPLETED, self.Status.CANCELLED]:
            return False
        return self.deadline < timezone.now().date()
    
    def get_progress(self):
        """Возвращает прогресс проекта в процентах"""
        from apps.tasks.models import Task
        tasks = Task.objects.filter(project=self)
        if not tasks.exists():
            return 0
        
        completed = tasks.filter(status='completed').count()
        return int((completed / tasks.count()) * 100)


class ProjectDocument(models.Model):
    """
    Документы проекта (договоры, ТЗ и т.д.)
    """
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='documents',
        verbose_name='Проект'
    )
    
    title = models.CharField(
        max_length=200,
        verbose_name='Название'
    )
    
    file = models.FileField(
        upload_to='project_documents/%Y/%m/',
        verbose_name='Файл'
    )
    
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата загрузки'
    )
    
    class Meta:
        verbose_name = 'Документ проекта'
        verbose_name_plural = 'Документы проекта'
    
    def __str__(self):
        return f"{self.project.project_name} - {self.title}"