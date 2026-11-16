from django.urls import path
from . import views

app_name = 'companies'

urlpatterns = [
    path('', views.company_list, name='company_list'),
    path('create/', views.company_create, name='company_create'),
    path('<int:pk>/', views.company_detail, name='company_detail'),
    path('<int:pk>/edit/', views.company_update, name='company_update'),
    path('<int:pk>/delete/', views.company_delete, name='company_delete'),
    path('<int:company_pk>/hrs/', views.company_hr_list, name='company_hr_list'),
    path('<int:company_pk>/hrs/add/', views.company_hr_create, name='company_hr_create'),
    path('<int:company_pk>/hrs/<int:pk>/delete/', views.company_hr_delete, name='company_hr_delete'),
    path('<int:company_pk>/documents/upload/', views.company_document_upload, name='company_document_upload'),
    path('<int:company_pk>/visits/', views.company_visit_list, name='company_visit_list'),
    path('<int:company_pk>/visits/add/', views.company_visit_create, name='company_visit_create'),
]
