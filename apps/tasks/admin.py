from django.contrib import admin
from .models import Task, TaskComment


class TaskCommentInline(admin.TabularInline):
    model = TaskComment
    extra = 0


@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ('task_name', 'project', 'status', 'priority', 'deadline', 'estimated_hours')
    list_filter = ('status', 'priority', 'project')
    search_fields = ('task_name', 'project__project_name')
    filter_horizontal = ('assigned_to',)
    readonly_fields = ('created_at', 'updated_at')
    inlines = [TaskCommentInline]
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('task_name', 'project', 'description')
        }),
        ('Исполнители', {
            'fields': ('assigned_to',)
        }),
        ('Оценка и стоимость', {
            'fields': ('estimated_hours', 'price')
        }),
        ('Даты', {
            'fields': ('start_date', 'deadline', 'completed_date')
        }),
        ('Статус и приоритет', {
            'fields': ('status', 'priority')
        }),
        ('Метаданные', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(TaskComment)
class TaskCommentAdmin(admin.ModelAdmin):
    list_display = ('task', 'author', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('task__task_name', 'text')