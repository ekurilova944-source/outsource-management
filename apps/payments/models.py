from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone
from apps.projects.models import Project
from apps.clients.models import Client


class Payment(models.Model):
    """
    Модель платежа
    Соответствует таблице payments из курсовой работы
    """
    class Status(models.TextChoices):
        PENDING = 'pending', 'Ожидает оплаты'
        COMPLETED = 'completed', 'Оплачен'
        FAILED = 'failed', 'Ошибка'
        REFUNDED = 'refunded', 'Возврат'

    class PaymentType(models.TextChoices):
        INVOICE = 'invoice', 'Счет'
        ADVANCE = 'advance', 'Аванс'
        FINAL = 'final', 'Окончательный расчет'
        MILESTONE = 'milestone', 'Этап'

    # Основная информация
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name='Проект'
    )
    
    client = models.ForeignKey(
        Client,
        on_delete=models.SET_NULL,
        null=True,
        related_name='payments',
        verbose_name='Клиент'
    )
    
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0)],
        verbose_name='Сумма (руб)'
    )
    
    payment_date = models.DateField(
        verbose_name='Дата платежа'
    )
    
    # Тип и статус
    payment_type = models.CharField(
        max_length=20,
        choices=PaymentType.choices,
        default=PaymentType.INVOICE,
        verbose_name='Тип платежа'
    )
    
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        verbose_name='Статус',
        db_index=True
    )
    
    # Детали
    invoice_number = models.CharField(
        max_length=50,
        blank=True,
        verbose_name='Номер счета'
    )
    
    description = models.TextField(
        blank=True,
        verbose_name='Описание'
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
        verbose_name = 'Платеж'
        verbose_name_plural = 'Платежи'
        ordering = ['-payment_date']
        indexes = [
            models.Index(fields=['project', 'status']),
            models.Index(fields=['payment_date']),
        ]
    
    def __str__(self):
        return f"Платеж {self.amount} руб. по проекту {self.project.project_name}"
    
    def clean(self):
        """Валидация: дата платежа не может быть в будущем"""
        if self.payment_date > timezone.now().date():
            from django.core.exceptions import ValidationError
            raise ValidationError('Дата платежа не может быть в будущем')


class Invoice(models.Model):
    """
    Счет на оплату
    """
    payment = models.OneToOneField(
        Payment,
        on_delete=models.CASCADE,
        related_name='invoice',
        verbose_name='Платеж'
    )
    
    number = models.CharField(
        max_length=50,
        unique=True,
        verbose_name='Номер счета'
    )
    
    issue_date = models.DateField(
        verbose_name='Дата выставления'
    )
    
    due_date = models.DateField(
        verbose_name='Срок оплаты'
    )
    
    file = models.FileField(
        upload_to='invoices/%Y/%m/',
        blank=True,
        verbose_name='Файл счета'
    )
    
    class Meta:
        verbose_name = 'Счет'
        verbose_name_plural = 'Счета'
    
    def __str__(self):
        return f"Счет №{self.number}"