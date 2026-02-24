from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.ReportListView.as_view(), name='list'),
    path('profitability/', views.ProfitabilityReportView.as_view(), name='profitability'),
    path('workload/', views.WorkloadReportView.as_view(), name='workload'),
    path('clients/', views.ClientsReportView.as_view(), name='clients'),
    path('payments/', views.PaymentsReportView.as_view(), name='payments'),
]