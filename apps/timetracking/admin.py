from django.contrib import admin
from django.utils.html import format_html
from .models import TimeEntry  # Только TimeEntry, без TimeEntryReview


@admin.register(TimeEntry)
class TimeEntryAdmin(admin.ModelAdmin):
    list_display = ('freelancer_info', 'task_info', 'work_date', 'hours_worked', 
                   'cost_display', 'status_colored', 'created_at')
    list_filter = ('status', 'work_date', 'freelancer')
    search_fields = ('freelancer__first_name', 'freelancer__last_name', 
                    'task__task_name', 'description')
    readonly_fields = ('created_at', 'updated_at', 'get_cost')
    raw_id_fields = ('freelancer', 'task')
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('freelancer', 'task', 'work_date', 'hours_worked')
        }),
        ('Детали', {
            'fields': ('description', 'status')
        }),
        ('Финансы', {
            'fields': ('get_cost',)
        }),
        ('Метаданные', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def freelancer_info(self, obj):
        return obj.freelancer.get_full_name()
    freelancer_info.short_description = 'Фрилансер'
    freelancer_info.admin_order_field = 'freelancer__last_name'
    
    def task_info(self, obj):
        return format_html('{}<br><small>{}</small>', 
                         obj.task.task_name,
                         obj.task.project.project_name)
    task_info.short_description = 'Задача / Проект'
    
    def cost_display(self, obj):
        return format_html('{} ₽', obj.get_cost())
    cost_display.short_description = 'Стоимость'
    
    def status_colored(self, obj):
        colors = {
            'draft': 'secondary',
            'submitted': 'primary',
            'approved': 'success',
            'rejected': 'danger',
        }
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            colors.get(obj.status, 'secondary'),
            obj.get_status_display()
        )
    status_colored.short_description = 'Статус'