# apps/freelancers/models.py
from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from django.urls import reverse
from apps.accounts.models import User  # Добавляем импорт User


class Specialization(models.Model):
    """Модель для специализаций фрилансеров"""
    name = models.CharField('Название', max_length=100, unique=True)
    description = models.TextField('Описание', blank=True)
    
    class Meta:
        verbose_name = 'Специализация'
        verbose_name_plural = 'Специализации'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Freelancer(models.Model):
    """Модель фрилансера"""
    
    class Status(models.TextChoices):
        ACTIVE = 'active', 'Активен'
        BUSY = 'busy', 'Занят'
        VACATION = 'vacation', 'В отпуске'
        INACTIVE = 'inactive', 'Неактивен'
    
    user = models.OneToOneField(
        User,  # Используем правильную модель User
        on_delete=models.CASCADE,
        related_name='freelancer_profile',
        verbose_name='Пользователь',
        null=True,
        blank=True
    )
    
    # Убрали дублирующиеся поля first_name, last_name, email
    # Теперь они берутся из user.first_name, user.last_name, user.email
    
    # Дополнительные поля, которых нет в User
    phone = models.CharField('Телефон', max_length=20, blank=True, default='')
    avatar = models.ImageField('Аватар', upload_to='freelancers/avatars/', blank=True, null=True)
    
    # Профессиональная информация
    specializations = models.ManyToManyField(
        Specialization,
        related_name='freelancers',
        verbose_name='Специализации',
        blank=True
    )
    hourly_rate = models.DecimalField(
        'Почасовая ставка (₽)',
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(500), MaxValueValidator(10000)],
        default=1000
    )
    experience_years = models.PositiveIntegerField('Опыт работы (лет)', default=0)
    portfolio_url = models.URLField('Портфолио', blank=True, default='')
    github_url = models.URLField('GitHub', blank=True, default='')
    linkedin_url = models.URLField('LinkedIn', blank=True, default='')
    
    # Статус и дополнительные поля
    status = models.CharField(
        'Статус',
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE
    )
    bio = models.TextField('О себе', blank=True, default='')
    skills = models.TextField('Навыки', help_text='Перечислите навыки через запятую', blank=True, default='')
    
    # Рейтинг и статистика
    rating = models.DecimalField('Рейтинг', max_digits=3, decimal_places=2, default=0.0)
    completed_tasks_count = models.PositiveIntegerField('Выполнено задач', default=0)
    total_hours_worked = models.PositiveIntegerField('Всего часов', default=0)
    
    # Даты
    created_at = models.DateTimeField('Дата создания', auto_now_add=True)
    updated_at = models.DateTimeField('Дата обновления', auto_now=True)
    
    class Meta:
        verbose_name = 'Фрилансер'
        verbose_name_plural = 'Фрилансеры'
        ordering = ['-rating']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['hourly_rate']),
        ]
    
    def __str__(self):
        # Берем имя из связанного пользователя
        if self.user:
            return f"{self.user.last_name} {self.user.first_name}".strip() or self.user.username
        return f"Фрилансер #{self.id}"
    
    def get_full_name(self):
        """Получить полное имя из связанного пользователя"""
        if self.user:
            return f"{self.user.last_name} {self.user.first_name}".strip()
        return ""
    
    def get_absolute_url(self):
        return reverse('freelancers:detail', kwargs={'pk': self.pk})
    
    def save(self, *args, **kwargs):
        # Если есть пользователь, синхронизируем email
        if self.user and not self.user.email:
            # Можно добавить логику синхронизации при необходимости
            pass
        super().save(*args, **kwargs)


class PortfolioItem(models.Model):
    """Портфолио фрилансера"""
    freelancer = models.ForeignKey(
        Freelancer,
        on_delete=models.CASCADE,
        related_name='portfolio_items'
    )
    title = models.CharField('Название', max_length=200)
    description = models.TextField('Описание', blank=True)
    image = models.ImageField('Изображение', upload_to='freelancers/portfolio/', blank=True, null=True)
    url = models.URLField('Ссылка на проект', blank=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)
    
    class Meta:
        verbose_name = 'Элемент портфолио'
        verbose_name_plural = 'Элементы портфолио'
        ordering = ['-created_at']
    
    def __str__(self):
        return self.title


class FreelancerReview(models.Model):
    """Отзывы о фрилансере"""
    freelancer = models.ForeignKey(
        Freelancer,
        on_delete=models.CASCADE,
        related_name='reviews'
    )
    project = models.ForeignKey(
        'projects.Project',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='freelancer_reviews'
    )
    rating = models.PositiveSmallIntegerField(
        'Оценка',
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    comment = models.TextField('Комментарий')
    created_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='given_reviews'
    )
    created_at = models.DateTimeField('Дата отзыва', auto_now_add=True)
    
    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Отзыв о {self.freelancer} - {self.rating}★"