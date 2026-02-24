from django.contrib import admin
from .models import Client

@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['company_name', 'contact_person', 'email', 'phone', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['company_name', 'contact_person', 'email', 'inn']
    list_editable = ['is_active']
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('company_name', 'contact_person', 'email', 'phone')
        }),
        ('Юридическая информация', {
            'fields': ('inn', 'kpp', 'legal_address', 'actual_address'),
            'classes': ('collapse',)
        }),
        ('Дополнительно', {
            'fields': ('notes', 'is_active')
        }),
    )