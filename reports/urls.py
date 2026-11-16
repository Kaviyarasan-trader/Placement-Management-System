from django.urls import path
from . import views

app_name = 'reports'

urlpatterns = [
    path('', views.report_dashboard, name='report_dashboard'),
    path('students/', views.student_report, name='student_report'),
    path('departments/', views.department_report, name='department_report'),
    path('placements/', views.placement_report, name='placement_report'),
    path('naac/', views.naac_report, name='naac_report'),
    path('nirf/', views.nirf_report, name='nirf_report'),
    path('export/students/', views.export_students_excel, name='export_students'),
    path('export/placements/', views.export_placements_excel, name='export_placements'),
]
