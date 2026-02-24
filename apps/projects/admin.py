from django.contrib import admin
from django.utils.html import format_html
from .models import Project, ProjectDocument
# Удаляем неправильный импорт TimeEntry


class ProjectDocumentInline(admin.TabularInline):
    model = ProjectDocument
    extra = 0
    readonly_fields = ('uploaded_at',)


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('project_name', 'client_link', 'budget', 'status_colored', 
                   'start_date', 'deadline', 'created_at')
    list_filter = ('status', 'start_date', 'deadline', 'client')
    search_fields = ('project_name', 'client__company_name', 'description')
    readonly_fields = ('created_at', 'updated_at', 'get_total_cost', 'get_total_paid', 'get_profit')
    inlines = [ProjectDocumentInline]
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('project_name', 'client', 'description')
        }),
        ('Бюджет и финансы', {
            'fields': ('budget', 'get_total_cost', 'get_total_paid', 'get_profit')
        }),
        ('Даты', {
            'fields': ('start_date', 'deadline', 'completed_date')
        }),
        ('Статус и управление', {
            'fields': ('status', 'project_manager')
        }),
        ('Метаданные', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    
    def client_link(self, obj):
        return format_html('<a href="/admin/clients/client/{}/change/">{}</a>', 
                         obj.client.id, obj.client.company_name)
    client_link.short_description = 'Клиент'
    
    def status_colored(self, obj):
        colors = {
            'planning': 'primary',
            'in_progress': 'success',
            'on_hold': 'warning',
            'completed': 'info',
            'cancelled': 'danger',
        }
        return format_html(
            '<span class="badge bg-{}">{}</span>',
            colors.get(obj.status, 'secondary'),
            obj.get_status_display()
        )
    status_colored.short_description = 'Статус'
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('client', 'project_manager')


@admin.register(ProjectDocument)
class ProjectDocumentAdmin(admin.ModelAdmin):
    list_display = ('title', 'project', 'uploaded_at')
    list_filter = ('project',)
    search_fields = ('title', 'project__project_name')
    readonly_fields = ('uploaded_at',)