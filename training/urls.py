from django.urls import path
from . import views

app_name = 'training'

urlpatterns = [
    path('', views.training_program_list, name='program_list'),
    path('categories/', views.training_category_list, name='category_list'),
    path('categories/add/', views.training_category_create, name='category_create'),
    path('categories/<int:pk>/edit/', views.training_category_update, name='category_update'),
    path('categories/<int:pk>/delete/', views.training_category_delete, name='category_delete'),
    path('create/', views.training_program_create, name='program_create'),
    path('<int:pk>/', views.training_program_detail, name='program_detail'),
    path('<int:pk>/edit/', views.training_program_update, name='program_update'),
    path('<int:program_pk>/sessions/', views.training_session_list, name='session_list'),
    path('<int:program_pk>/sessions/add/', views.training_session_create, name='session_create'),
    path('sessions/<int:session_pk>/attendance/', views.training_attendance_mark, name='attendance_mark'),
]
