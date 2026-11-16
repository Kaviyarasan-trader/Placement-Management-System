from django.urls import path
from . import views

app_name = 'alumni'

urlpatterns = [
    path('', views.alumni_list, name='alumni_list'),
    path('<int:pk>/', views.alumni_detail, name='alumni_detail'),
    path('register/', views.alumni_register, name='alumni_register'),
    path('events/', views.alumni_event_list, name='alumni_event_list'),
    path('events/create/', views.alumni_event_create, name='alumni_event_create'),
    path('feedback/add/', views.alumni_feedback_add, name='alumni_feedback_add'),
]
