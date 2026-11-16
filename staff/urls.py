from django.urls import path
from . import views

app_name = 'staff'

urlpatterns = [
    path('', views.staff_list, name='staff_list'),
    path('create/', views.staff_create, name='staff_create'),
    path('delete-all/', views.staff_delete_all, name='staff_delete_all'),
    path('<int:pk>/', views.staff_detail, name='staff_detail'),
    path('<int:pk>/edit/', views.staff_update, name='staff_update'),
    path('<int:pk>/deactivate/', views.staff_deactivate, name='staff_deactivate'),
    path('<int:pk>/delete/', views.staff_delete, name='staff_delete'),
]
