from django.urls import path
from . import views

app_name = 'academics'

urlpatterns = [
    path('academic-years/', views.academic_year_list, name='academic_year_list'),
    path('academic-years/create/', views.academic_year_create, name='academic_year_create'),
    path('academic-years/<int:pk>/edit/', views.academic_year_update, name='academic_year_update'),
    path('academic-years/<int:pk>/delete/', views.academic_year_delete, name='academic_year_delete'),
    path('departments/', views.department_list, name='department_list'),
    path('departments/create/', views.department_create, name='department_create'),
    path('departments/<int:pk>/edit/', views.department_update, name='department_update'),
    path('departments/<int:pk>/delete/', views.department_delete, name='department_delete'),
    path('courses/', views.course_list, name='course_list'),
    path('courses/create/', views.course_create, name='course_create'),
    path('courses/<int:pk>/edit/', views.course_update, name='course_update'),
    path('courses/<int:pk>/delete/', views.course_delete, name='course_delete'),
    path('years/', views.year_list, name='year_list'),
    path('years/create/', views.year_create, name='year_create'),
    path('years/<int:pk>/edit/', views.year_update, name='year_update'),
    path('years/<int:pk>/delete/', views.year_delete, name='year_delete'),
    path('sections/', views.section_list, name='section_list'),
    path('sections/create/', views.section_create, name='section_create'),
    path('sections/<int:pk>/edit/', views.section_update, name='section_update'),
    path('sections/<int:pk>/delete/', views.section_delete, name='section_delete'),
    path('api/years-by-department/', views.api_years_by_department, name='api_years_by_department'),
    path('api/courses-by-department/', views.api_courses_by_department, name='api_courses_by_department'),
    path('api/all-years/', views.api_all_years, name='api_all_years'),
    path('placement-config/', views.placement_config_view, name='placement_config'),
]
