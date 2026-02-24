from django.contrib import admin
from .models import Payment, Invoice


class InvoiceInline(admin.StackedInline):
    model = Invoice
    can_delete = False


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'project', 'amount', 'payment_date', 'status', 'payment_type')
    list_filter = ('status', 'payment_type', 'payment_date')
    search_fields = ('project__project_name', 'client__company_name', 'invoice_number')
    readonly_fields = ('created_at', 'updated_at')
    inlines = [InvoiceInline]
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('project', 'client', 'amount', 'payment_date')
        }),
        ('Тип и статус', {
            'fields': ('payment_type', 'status')
        }),
        ('Детали', {
            'fields': ('invoice_number', 'description')
        }),
        ('Метаданные', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ('number', 'payment', 'issue_date', 'due_date')
    list_filter = ('issue_date', 'due_date')
    search_fields = ('number', 'payment__project__project_name')