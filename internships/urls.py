from django.urls import path
from . import views

app_name = 'internships'

urlpatterns = [
    path('', views.internship_list, name='internship_list'),
    path('create/', views.internship_create, name='internship_create'),
    path('<int:pk>/', views.internship_detail, name='internship_detail'),
    path('<int:pk>/apply/', views.internship_apply, name='internship_apply'),
]
