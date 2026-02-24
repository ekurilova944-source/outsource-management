from django.db import models
from django.core.validators import EmailValidator, RegexValidator
from django.urls import reverse

class Client(models.Model):
    """Модель клиента (компании-заказчика)"""
    
    company_name = models.CharField(
        max_length=200, 
        verbose_name="Название компании",
        db_index=True
    )
    contact_person = models.CharField(
        max_length=100, 
        verbose_name="Контактное лицо"
    )
    email = models.EmailField(
        max_length=100, 
        verbose_name="Email",
        validators=[EmailValidator(message="Введите корректный email адрес")],
        unique=True,
        db_index=True
    )
    phone = models.CharField(
        max_length=20, 
        verbose_name="Телефон",
        validators=[
            RegexValidator(
                regex=r'^\+?1?\d{9,15}$',
                message="Телефон должен быть в формате: '+999999999'. Допускается до 15 цифр."
            )
        ]
    )
    
    inn = models.CharField(
        max_length=12, 
        verbose_name="ИНН", 
        blank=True, 
        null=True,
        help_text="Идентификационный номер налогоплательщика"
    )
    kpp = models.CharField(
        max_length=9, 
        verbose_name="КПП", 
        blank=True, 
        null=True
    )
    legal_address = models.TextField(
        max_length=500, 
        verbose_name="Юридический адрес", 
        blank=True, 
        null=True
    )
    actual_address = models.TextField(
        max_length=500, 
        verbose_name="Фактический адрес", 
        blank=True, 
        null=True
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True, 
        verbose_name="Дата создания"
    )
    updated_at = models.DateTimeField(
        auto_now=True, 
        verbose_name="Дата обновления"
    )
    
    is_active = models.BooleanField(
        default=True, 
        verbose_name="Активен",
        help_text="Отметьте, чтобы скрыть клиента (архивация)"
    )
    
    notes = models.TextField(
        max_length=1000, 
        verbose_name="Заметки", 
        blank=True, 
        null=True,
        help_text="Дополнительная информация о клиенте"
    )

    class Meta:
        verbose_name = "Клиент"
        verbose_name_plural = "Клиенты"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['company_name']),
            models.Index(fields=['email']),
            models.Index(fields=['is_active']),
        ]

    def __str__(self):
        return self.company_name

    def get_absolute_url(self):
        return reverse('clients:client_detail', args=[self.pk])