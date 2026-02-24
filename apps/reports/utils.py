# apps/reports/utils.py
from django.db.models import Sum, Count, Q, F, Avg
from django.utils import timezone
from datetime import timedelta
from decimal import Decimal
import csv
from django.http import HttpResponse
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
import io


class BaseReport:
    """Базовый класс для всех отчетов"""
    
    def __init__(self, filters=None):
        self.filters = filters or {}
        
    def get_data(self):
        """Должен быть переопределен в дочерних классах"""
        raise NotImplementedError
    
    def get_context_data(self):
        """Возвращает данные для шаблона"""
        data = self.get_data()
        totals = self.get_totals(data)
        return {
            'data': data,
            'totals': totals,
            'filters': self.filters,
        }
    
    def get_totals(self, data):
        """Рассчитывает итоговые значения (можно переопределить)"""
        return {}
    
    def export_csv(self):
        """Экспорт в CSV"""
        data = self.get_data()
        
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = f'attachment; filename="{self.__class__.__name__}.csv"'
        
        writer = csv.writer(response)
        # Запись заголовков
        if data:
            writer.writerow(data[0].keys())
            # Запись данных
            for row in data:
                writer.writerow(row.values())
        
        return response
    
    def export_pdf(self):
        """Экспорт в PDF"""
        data = self.get_data()
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=72, leftMargin=72, topMargin=72, bottomMargin=18)
        
        elements = []
        styles = getSampleStyleSheet()
        
        # Заголовок отчета
        title = Paragraph(f"Отчет: {self.__class__.__name__}", styles['Title'])
        elements.append(title)
        
        # Таблица с данными
        if data:
            # Подготовка данных для таблицы
            table_data = [list(data[0].keys())]  # Заголовки
            for row in data:
                table_data.append([str(value) for value in row.values()])
            
            # Создание таблицы
            table = Table(table_data)
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
                ('GRID', (0, 0), (-1, -1), 1, colors.black)
            ]))
            elements.append(table)
        
        doc.build(elements)
        pdf = buffer.getvalue()
        buffer.close()
        
        response = HttpResponse(content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{self.__class__.__name__}.pdf"'
        response.write(pdf)
        
        return response


class DateRangeMixin:
    """Миксин для фильтрации по датам"""
    
    def apply_date_filter(self, queryset, date_field, start_date, end_date):
        """Применяет фильтр по датам к queryset"""
        if start_date:
            queryset = queryset.filter(**{f'{date_field}__gte': start_date})
        if end_date:
            queryset = queryset.filter(**{f'{date_field}__lte': end_date})
        return queryset
    
    def get_date_filters(self):
        """Возвращает фильтры по датам из self.filters"""
        start_date = self.filters.get('start_date')
        end_date = self.filters.get('end_date')
        
        if start_date and isinstance(start_date, str):
            start_date = timezone.datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date and isinstance(end_date, str):
            end_date = timezone.datetime.strptime(end_date, '%Y-%m-%d').date()
            
        return start_date, end_date
