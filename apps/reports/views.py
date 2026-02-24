# apps/reports/views.py
from django.views.generic import ListView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Sum, Count, Q, F, Avg, DecimalField, FloatField
from django.db.models.functions import Coalesce
from django.utils import timezone
from datetime import timedelta, datetime
from django.shortcuts import render
from django.http import JsonResponse
from django.urls import reverse
from decimal import Decimal

from apps.projects.models import Project
from apps.freelancers.models import Freelancer
from apps.clients.models import Client
from apps.payments.models import Payment
from apps.timetracking.models import TimeEntry
from apps.tasks.models import Task
from apps.accounts.models import User

from .utils import BaseReport, DateRangeMixin


class ReportListView(LoginRequiredMixin, TemplateView):
    """Страница со списком доступных отчетов"""
    template_name = 'reports/report_list.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Список доступных отчетов
        reports = [
            {
                'id': 'profitability',
                'name': 'Рентабельность проектов',
                'description': 'Анализ прибыльности по каждому проекту: бюджет, затраты, прибыль, маржинальность',
                'icon': 'fa-chart-line',
                'url': reverse('reports:profitability'),
                'color': 'primary'
            },
            {
                'id': 'workload',
                'name': 'Загрузка фрилансеров',
                'description': 'Анализ загруженности фрилансеров: отработанные часы, проекты, загрузка в процентах',
                'icon': 'fa-users',
                'url': reverse('reports:workload'),
                'color': 'success'
            },
            {
                'id': 'clients',
                'name': 'Топ клиентов по выручке',
                'description': 'Рейтинг клиентов по сумме платежей, количеству проектов и среднему чеку',
                'icon': 'fa-star',
                'url': reverse('reports:clients'),
                'color': 'warning'
            },
            {
                'id': 'payments',
                'name': 'Платежная дисциплина',
                'description': 'Статистика по платежам: просрочки, средний срок оплаты, статусы платежей',
                'icon': 'fa-credit-card',
                'url': reverse('reports:payments'),
                'color': 'info'
            },
        ]
        
        # Фильтруем отчеты в зависимости от роли пользователя
        user_role = self.request.user.role
        if user_role == 'accountant':
            # Бухгалтер видит все отчеты
            context['reports'] = reports
        elif user_role == 'chief_project_manager':
            # Менеджер видит все отчеты, кроме платежной дисциплины (опционально)
            context['reports'] = [r for r in reports if r['id'] != 'payments']
        else:
            # Фрилансеры не видят отчеты
            context['reports'] = []
            context['no_access'] = True
            
        return context


class ProfitabilityReportView(LoginRequiredMixin, TemplateView, DateRangeMixin):
    """Отчет по рентабельности проектов"""
    template_name = 'reports/report_detail.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Получаем фильтры
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        status = self.request.GET.get('status')
        
        # Базовый queryset проектов
        projects = Project.objects.all()
        
        # Применяем фильтры
        if status:
            projects = projects.filter(status=status)
        
        # Если указан период, фильтруем проекты по дате создания
        if start_date:
            projects = projects.filter(created_at__date__gte=start_date)
        if end_date:
            projects = projects.filter(created_at__date__lte=end_date)
        
        # Собираем данные для отчета
        report_data = []
        total_budget = 0
        total_cost = 0
        total_profit = 0
        
        for project in projects:
            # Получаем затраты (оплата фрилансерам)
            actual_cost = project.get_total_cost()
            
            # Получаем доход (оплаты от клиента)
            total_paid = project.get_total_paid()
            
            # Прибыль
            profit = total_paid - actual_cost
            
            # Маржинальность
            if total_paid > 0:
                margin = (profit / total_paid) * 100
            else:
                margin = 0
            
            # Собираем данные
            project_info = {
                'project_id': project.id,
                'project_name': project.project_name,
                'client': project.client.company_name if project.client else '—',
                'status': project.get_status_display(),
                'status_code': project.status,
                'budget': float(project.budget),
                'actual_cost': float(actual_cost),
                'total_paid': float(total_paid),
                'profit': float(profit),
                'margin': round(float(margin), 2),
                'start_date': project.start_date,
                'deadline': project.deadline,
            }
            report_data.append(project_info)
            
            # Подсчет итогов
            total_budget += float(project.budget)
            total_cost += float(actual_cost)
            total_profit += float(profit)
        
        # Общая маржинальность
        total_margin = (total_profit / total_budget * 100) if total_budget > 0 else 0
        
        context['report'] = {
            'id': 'profitability',
            'name': 'Отчет по рентабельности проектов',
            'description': 'Анализ прибыльности по каждому проекту',
            'icon': 'fa-chart-line',
            'data': report_data,
            'totals': {
                'budget': round(total_budget, 2),
                'actual_cost': round(total_cost, 2),
                'profit': round(total_profit, 2),
                'margin': round(total_margin, 2),
                'projects_count': len(report_data),
            }
        }
        
        # Данные для графика (топ-10 проектов по прибыли)
        chart_data = {
            'labels': [p['project_name'][:20] + '...' if len(p['project_name']) > 20 else p['project_name'] 
                      for p in sorted(report_data, key=lambda x: x['profit'], reverse=True)[:10]],
            'profits': [p['profit'] for p in sorted(report_data, key=lambda x: x['profit'], reverse=True)[:10]],
            'margins': [p['margin'] for p in sorted(report_data, key=lambda x: x['profit'], reverse=True)[:10]],
        }
        context['chart_data'] = chart_data
        
        # Статусы для фильтра
        context['status_choices'] = Project.Status.choices
        context['current_filters'] = {
            'start_date': start_date,
            'end_date': end_date,
            'status': status,
        }
        
        return context


class WorkloadReportView(LoginRequiredMixin, TemplateView, DateRangeMixin):
    """Отчет по загрузке фрилансеров"""
    template_name = 'reports/report_detail.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Получаем фильтры
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        specialization = self.request.GET.get('specialization')
        
        # Парсим даты
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d').date()
        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d').date()
        
        # Если даты не указаны, берем текущий месяц
        if not start_date and not end_date:
            today = timezone.now().date()
            start_date = today.replace(day=1)
            # Последний день месяца
            next_month = start_date.replace(day=28) + timedelta(days=4)
            end_date = next_month - timedelta(days=next_month.day)
        
        # Количество рабочих дней в периоде (пн-пт)
        working_days = 0
        current = start_date
        while current <= end_date:
            if current.weekday() < 5:  # 0-4 = пн-пт
                working_days += 1
            current += timedelta(days=1)
        
        # Максимальное количество часов (8 часов в день)
        max_hours = working_days * 8
        
        # Базовый queryset фрилансеров
        freelancers = Freelancer.objects.all()
        
        # Фильтр по специализации
        if specialization:
            freelancers = freelancers.filter(specializations__id=specialization)
        
        # Собираем данные
        report_data = []
        total_hours = 0
        total_freelancers = 0
        
        for freelancer in freelancers:
            # Получаем записи времени за период
            time_entries = TimeEntry.objects.filter(
                freelancer=freelancer,
                work_date__gte=start_date,
                work_date__lte=end_date
            )
            
            total_hours_worked = time_entries.aggregate(
                total=Sum('hours_worked')
            )['total'] or 0
            
            # Количество проектов
            projects_count = Task.objects.filter(
                assigned_to=freelancer,
                time_entries__work_date__gte=start_date,
                time_entries__work_date__lte=end_date
            ).values('project').distinct().count()
            
            # Процент загрузки
            if max_hours > 0:
                workload_percent = min(round((total_hours_worked / max_hours) * 100, 1), 100)
            else:
                workload_percent = 0
            
            # Статус загрузки
            if workload_percent > 90:
                workload_status = 'critical'
                workload_status_display = 'Критическая'
            elif workload_percent > 70:
                workload_status = 'high'
                workload_status_display = 'Высокая'
            elif workload_percent > 30:
                workload_status = 'medium'
                workload_status_display = 'Средняя'
            else:
                workload_status = 'low'
                workload_status_display = 'Низкая'
            
            if total_hours_worked > 0:
                report_data.append({
                    'freelancer_id': freelancer.id,
                    'freelancer_name': freelancer.get_full_name(),
                    'specializations': ', '.join([s.name for s in freelancer.specializations.all()]),
                    'hourly_rate': float(freelancer.hourly_rate),
                    'total_hours': float(total_hours_worked),
                    'projects_count': projects_count,
                    'workload_percent': workload_percent,
                    'workload_status': workload_status,
                    'workload_status_display': workload_status_display,
                    'earned': float(total_hours_worked * freelancer.hourly_rate),
                })
                total_hours += float(total_hours_worked)
                total_freelancers += 1
        
        # Сортируем по загрузке (от самых загруженных)
        report_data.sort(key=lambda x: x['workload_percent'], reverse=True)
        
        context['report'] = {
            'id': 'workload',
            'name': 'Отчет по загрузке фрилансеров',
            'description': f'Период: {start_date.strftime("%d.%m.%Y")} - {end_date.strftime("%d.%m.%Y")}',
            'icon': 'fa-users',
            'data': report_data,
            'totals': {
                'total_hours': round(total_hours, 1),
                'active_freelancers': total_freelancers,
                'avg_workload': round(total_hours / (total_freelancers * max_hours) * 100, 1) if total_freelancers > 0 and max_hours > 0 else 0,
                'period_days': working_days,
                'max_hours': max_hours,
            }
        }
        
        # Данные для круговой диаграммы по статусам загрузки
        status_counts = {'critical': 0, 'high': 0, 'medium': 0, 'low': 0}
        for f in report_data:
            status_counts[f['workload_status']] += 1
        
        context['chart_data'] = {
            'labels': ['Критическая (>90%)', 'Высокая (70-90%)', 'Средняя (30-70%)', 'Низкая (<30%)'],
            'values': [status_counts['critical'], status_counts['high'], status_counts['medium'], status_counts['low']],
        }
        
        # Специализации для фильтра
        from apps.freelancers.models import Specialization
        context['specializations'] = Specialization.objects.all()
        context['current_filters'] = {
            'start_date': start_date.strftime('%Y-%m-%d') if start_date else None,
            'end_date': end_date.strftime('%Y-%m-%d') if end_date else None,
            'specialization': specialization,
        }
        
        return context


class ClientsReportView(LoginRequiredMixin, TemplateView, DateRangeMixin):
    """Отчет по клиентам (топ по выручке)"""
    template_name = 'reports/report_detail.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Получаем фильтры
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        
        # Базовый queryset клиентов
        clients = Client.objects.filter(is_active=True)
        
        # Собираем данные
        report_data = []
        total_revenue = 0
        total_projects = 0
        total_payments = 0
        
        for client in clients:
            # Фильтруем проекты клиента
            projects = client.projects.all()
            
            # Если указан период, фильтруем платежи по дате
            payments = Payment.objects.filter(
                client=client,
                status='completed'
            )
            
            if start_date:
                payments = payments.filter(payment_date__gte=start_date)
            if end_date:
                payments = payments.filter(payment_date__lte=end_date)
            
            # Сумма платежей
            total_paid = payments.aggregate(
                total=Sum('amount')
            )['total'] or 0
            
            # Количество проектов
            projects_count = projects.count()
            
            # Количество платежей
            payments_count = payments.count()
            
            # Средний чек
            if payments_count > 0:
                avg_payment = total_paid / payments_count
            else:
                avg_payment = 0
            
            if total_paid > 0:
                report_data.append({
                    'client_id': client.id,
                    'client_name': client.company_name,
                    'contact_person': client.contact_person,
                    'email': client.email,
                    'phone': client.phone,
                    'projects_count': projects_count,
                    'payments_count': payments_count,
                    'total_paid': float(total_paid),
                    'avg_payment': float(avg_payment),
                    'last_payment_date': payments.order_by('-payment_date').first().payment_date if payments.exists() else None,
                })
                
                total_revenue += float(total_paid)
                total_projects += projects_count
                total_payments += payments_count
        
        # Сортируем по сумме платежей (от самых крупных)
        report_data.sort(key=lambda x: x['total_paid'], reverse=True)
        
        context['report'] = {
            'id': 'clients',
            'name': 'Топ клиентов по выручке',
            'description': 'Рейтинг клиентов по сумме платежей и количеству проектов',
            'icon': 'fa-star',
            'data': report_data,
            'totals': {
                'total_revenue': round(total_revenue, 2),
                'total_clients': len(report_data),
                'total_projects': total_projects,
                'total_payments': total_payments,
                'avg_client_revenue': round(total_revenue / len(report_data), 2) if report_data else 0,
            }
        }
        
        # Данные для графика (топ-10 клиентов)
        chart_data = {
            'labels': [c['client_name'][:20] + '...' if len(c['client_name']) > 20 else c['client_name'] 
                      for c in report_data[:10]],
            'revenue': [c['total_paid'] for c in report_data[:10]],
        }
        context['chart_data'] = chart_data
        
        context['current_filters'] = {
            'start_date': start_date,
            'end_date': end_date,
        }
        
        return context


class PaymentsReportView(LoginRequiredMixin, TemplateView, DateRangeMixin):
    """Отчет по платежной дисциплине"""
    template_name = 'reports/report_detail.html'
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Получаем фильтры
        start_date = self.request.GET.get('start_date')
        end_date = self.request.GET.get('end_date')
        status = self.request.GET.get('status')
        
        # Базовый queryset платежей
        payments = Payment.objects.all()
        
        # Применяем фильтры
        if status:
            payments = payments.filter(status=status)
        if start_date:
            payments = payments.filter(payment_date__gte=start_date)
        if end_date:
            payments = payments.filter(payment_date__lte=end_date)
        
        # Статистика по статусам
        status_stats = {
            'pending': payments.filter(status='pending').aggregate(
                count=Count('id'), 
                total=Sum('amount')
            ),
            'completed': payments.filter(status='completed').aggregate(
                count=Count('id'), 
                total=Sum('amount')
            ),
            'failed': payments.filter(status='failed').aggregate(
                count=Count('id'), 
                total=Sum('amount')
            ),
            'refunded': payments.filter(status='refunded').aggregate(
                count=Count('id'), 
                total=Sum('amount')
            ),
        }
        
        # Просроченные платежи (pending и payment_date в прошлом)
        overdue_payments = payments.filter(
            status='pending',
            payment_date__lt=timezone.now().date()
        )
        
        # Средний срок оплаты (для завершенных платежей)
        completed_payments = payments.filter(status='completed')
        avg_days = 0
        if completed_payments.exists():
            # Здесь нужна логика расчета дней между выставлением счета и оплатой
            # Для примера возьмем среднее значение
            avg_days = 15
        
        # Собираем детальные данные
        report_data = []
        for payment in payments[:50]:  # Ограничим до 50 записей
            report_data.append({
                'payment_id': payment.id,
                'project': payment.project.project_name,
                'client': payment.client.company_name if payment.client else '—',
                'amount': float(payment.amount),
                'payment_date': payment.payment_date,
                'type': payment.get_payment_type_display(),
                'status': payment.get_status_display(),
                'status_code': payment.status,
                'is_overdue': payment.status == 'pending' and payment.payment_date < timezone.now().date(),
            })
        
        context['report'] = {
            'id': 'payments',
            'name': 'Отчет по платежной дисциплине',
            'description': 'Статистика по платежам и просрочкам',
            'icon': 'fa-credit-card',
            'data': report_data,
            'totals': {
                'total_payments': payments.count(),
                'total_amount': round(payments.aggregate(Sum('amount'))['amount__sum'] or 0, 2),
                'avg_payment': round(payments.aggregate(Avg('amount'))['amount__avg'] or 0, 2),
                'overdue_count': overdue_payments.count(),
                'overdue_amount': round(overdue_payments.aggregate(Sum('amount'))['amount__sum'] or 0, 2),
                'avg_days_to_pay': avg_days,
                'pending_count': status_stats['pending']['count'] or 0,
                'pending_amount': round(status_stats['pending']['total'] or 0, 2),
                'completed_count': status_stats['completed']['count'] or 0,
                'completed_amount': round(status_stats['completed']['total'] or 0, 2),
            }
        }
        
        # Данные для графика
        context['chart_data'] = {
            'labels': ['Ожидают', 'Оплачены', 'Ошибки', 'Возвраты'],
            'values': [
                status_stats['pending']['count'] or 0,
                status_stats['completed']['count'] or 0,
                status_stats['failed']['count'] or 0,
                status_stats['refunded']['count'] or 0,
            ],
            'amounts': [
                float(status_stats['pending']['total'] or 0),
                float(status_stats['completed']['total'] or 0),
                float(status_stats['failed']['total'] or 0),
                float(status_stats['refunded']['total'] or 0),
            ]
        }
        
        # Статусы для фильтра
        context['status_choices'] = Payment.Status.choices
        context['current_filters'] = {
            'start_date': start_date,
            'end_date': end_date,
            'status': status,
        }
        
        return context


# API для экспорта
def export_report_csv(request, report_id):
    """Экспорт отчета в CSV"""
    if report_id == 'profitability':
        report = ProfitabilityReportView()
        report.request = request
        data = report.get_context_data()['report']['data']
        # Здесь логика экспорта
        # ...
    # Аналогично для других отчетов
    pass