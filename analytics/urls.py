from django.urls import path
from . import views

app_name = 'analytics'

urlpatterns = [
    path('placement/', views.placement_analytics, name='placement_analytics'),
    path('students/', views.student_analytics, name='student_analytics'),
]
