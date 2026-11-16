from django.urls import path
from . import views

app_name = 'placements'

urlpatterns = [
    path('', views.drive_list, name='drive_list'),
    path('create/', views.drive_create, name='drive_create'),
    path('<int:pk>/', views.drive_detail, name='drive_detail'),
    path('<int:pk>/edit/', views.drive_update, name='drive_update'),
    path('<int:pk>/delete/', views.drive_delete, name='drive_delete'),
    path('<int:pk>/register/', views.drive_register, name='drive_register'),
    path('<int:pk>/cancel-registration/', views.drive_cancel_registration, name='drive_cancel_registration'),
    path('<int:pk>/generate-eligibility/', views.generate_eligible_students, name='generate_eligible'),
    path('<int:pk>/results/', views.result_list, name='result_list'),
    path('<int:drive_pk>/results/add/', views.result_create, name='result_create'),
    path('<int:pk>/results/inline-update/', views.result_update_inline, name='result_update_inline'),
    path('<int:drive_pk>/results/inline-create/', views.result_create_inline, name='result_create_inline'),
    path('<int:drive_pk>/results/bulk-update/', views.bulk_result_update, name='bulk_result_update'),
    path('my-placements/', views.my_placements, name='my_placements'),
]
