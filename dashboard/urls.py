from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.main_dashboard, name='main'),
    path('super-admin/', views.super_admin_dashboard, name='super_admin'),
    path('principal/', views.principal_dashboard, name='principal'),
    path('placement-officer/', views.placement_officer_dashboard, name='placement_officer'),
    path('hod/', views.hod_dashboard, name='hod'),
    path('class-advisor/', views.class_advisor_dashboard, name='class_advisor'),
    path('student/', views.student_dashboard, name='student'),
    path('company-hr/', views.company_hr_dashboard, name='company_hr'),
    path('alumni/', views.alumni_dashboard, name='alumni'),
]
