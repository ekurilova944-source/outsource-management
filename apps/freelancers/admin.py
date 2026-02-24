from django.contrib import admin
from django.utils.html import format_html
from .models import Freelancer, Specialization, PortfolioItem, FreelancerReview


class PortfolioItemInline(admin.TabularInline):
    """Инлайн для элементов портфолио"""
    model = PortfolioItem
    extra = 1
    fields = ['title', 'image', 'url']


class FreelancerReviewInline(admin.TabularInline):
    """Инлайн для отзывов"""
    model = FreelancerReview
    extra = 0
    fields = ['rating', 'comment', 'created_by', 'created_at']
    readonly_fields = ['created_at']
    can_delete = True


@admin.register(Freelancer)
class FreelancerAdmin(admin.ModelAdmin):
    """Админ-класс для фрилансеров"""
    
    # Используем поля из связанной модели user
    list_display = [
        'get_last_name', 
        'get_first_name', 
        'get_email', 
        'get_phone', 
        'hourly_rate', 
        'status',
        'rating',
        'get_specializations'
    ]
    
    list_filter = ['status', 'specializations', 'rating', 'created_at']
    search_fields = ['user__last_name', 'user__first_name', 'user__email', 'phone', 'skills']
    
    fieldsets = (
        ('Связь с пользователем', {
            'fields': ('user',)
        }),
        ('Контактная информация', {
            'fields': ('phone', 'avatar')
        }),
        ('Профессиональная информация', {
            'fields': ('specializations', 'hourly_rate', 'experience_years', 
                      'portfolio_url', 'github_url', 'linkedin_url')
        }),
        ('Статус и описание', {
            'fields': ('status', 'bio', 'skills')
        }),
        ('Статистика', {
            'fields': ('rating', 'completed_tasks_count', 'total_hours_worked'),
            'classes': ('collapse',)
        }),
        ('Даты', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    readonly_fields = ['created_at', 'updated_at', 'rating', 'completed_tasks_count', 'total_hours_worked']
    inlines = [PortfolioItemInline, FreelancerReviewInline]
    
    # Кастомные методы для отображения полей из связанного пользователя
    def get_last_name(self, obj):
        return obj.user.last_name if obj.user else '-'
    get_last_name.short_description = 'Фамилия'
    get_last_name.admin_order_field = 'user__last_name'
    
    def get_first_name(self, obj):
        return obj.user.first_name if obj.user else '-'
    get_first_name.short_description = 'Имя'
    get_first_name.admin_order_field = 'user__first_name'
    
    def get_email(self, obj):
        return obj.user.email if obj.user else '-'
    get_email.short_description = 'Email'
    get_email.admin_order_field = 'user__email'
    
    def get_phone(self, obj):
        return obj.phone or '-'
    get_phone.short_description = 'Телефон'
    
    def get_specializations(self, obj):
        return ", ".join([s.name for s in obj.specializations.all()[:3]])
    get_specializations.short_description = 'Специализации'
    
    def avatar_preview(self, obj):
        if obj.avatar:
            return format_html('<img src="{}" width="50" height="50" style="object-fit: cover; border-radius: 50%;" />', obj.avatar.url)
        return '-'
    avatar_preview.short_description = 'Аватар'
    
    actions = ['activate_freelancers', 'deactivate_freelancers', 'recalculate_rating']
    
    def activate_freelancers(self, request, queryset):
        """Активировать выбранных фрилансеров"""
        updated = queryset.update(status='active')
        self.message_user(request, f'{updated} фрилансеров активировано')
    activate_freelancers.short_description = "Активировать выбранных фрилансеров"
    
    def deactivate_freelancers(self, request, queryset):
        """Деактивировать выбранных фрилансеров"""
        updated = queryset.update(status='inactive')
        self.message_user(request, f'{updated} фрилансеров деактивировано')
    deactivate_freelancers.short_description = "Деактивировать выбранных фрилансеров"
    
    def recalculate_rating(self, request, queryset):
        """Пересчитать рейтинг на основе отзывов"""
        for freelancer in queryset:
            reviews = freelancer.reviews.all()
            if reviews:
                avg_rating = sum(r.rating for r in reviews) / reviews.count()
                freelancer.rating = round(avg_rating, 2)
                freelancer.save()
        self.message_user(request, f'Рейтинг пересчитан для {queryset.count()} фрилансеров')
    recalculate_rating.short_description = "Пересчитать рейтинг"


@admin.register(Specialization)
class SpecializationAdmin(admin.ModelAdmin):
    """Админ-класс для специализаций"""
    list_display = ['name', 'description_short', 'freelancers_count']
    search_fields = ['name']
    
    def description_short(self, obj):
        return obj.description[:50] + '...' if len(obj.description) > 50 else obj.description
    description_short.short_description = 'Описание'
    
    def freelancers_count(self, obj):
        return obj.freelancers.count()
    freelancers_count.short_description = 'Кол-во фрилансеров'


@admin.register(PortfolioItem)
class PortfolioItemAdmin(admin.ModelAdmin):
    """Админ-класс для элементов портфолио"""
    list_display = ['title', 'freelancer', 'created_at', 'has_image', 'has_url']
    list_filter = ['created_at']
    search_fields = ['title', 'freelancer__user__last_name']
    
    def has_image(self, obj):
        return bool(obj.image)
    has_image.short_description = 'Изображение'
    has_image.boolean = True
    
    def has_url(self, obj):
        return bool(obj.url)
    has_url.short_description = 'Ссылка'
    has_url.boolean = True


@admin.register(FreelancerReview)
class FreelancerReviewAdmin(admin.ModelAdmin):
    """Админ-класс для отзывов"""
    list_display = ['freelancer', 'rating', 'comment_short', 'created_by', 'created_at']
    list_filter = ['rating', 'created_at']
    search_fields = ['freelancer__user__last_name', 'comment']
    date_hierarchy = 'created_at'
    
    def comment_short(self, obj):
        return obj.comment[:50] + '...' if len(obj.comment) > 50 else obj.comment
    comment_short.short_description = 'Комментарий'
    
    readonly_fields = ['created_at']