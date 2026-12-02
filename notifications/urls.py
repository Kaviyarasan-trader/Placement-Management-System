from django.urls import path

from . import views

app_name = 'notifications'

urlpatterns = [
    # General user notification views
    path('', views.notification_list, name='notification_list'),
    path('<int:pk>/', views.notification_detail, name='notification_detail'),
    path('<int:pk>/read/', views.notification_mark_read, name='notification_mark_read'),
    path('mark-read/', views.notification_mark_read, name='notification_mark_read_legacy'),
    path('mark-all-read/', views.notification_mark_all_read, name='notification_mark_all_read'),
    path('<int:pk>/delete/', views.notification_delete, name='notification_delete'),
    path('unread-count/', views.unread_count, name='unread_count'),
    path('recipients/search/', views.recipient_search, name='recipient_search'),

    # Send views
    path('send/', views.notification_create, name='notification_create'),
    path('send/bulk/', views.notification_send_bulk, name='notification_send_bulk'),

    # Template views
    path('templates/', views.notification_template_list, name='template_list'),
    path('templates/add/', views.notification_template_create, name='template_create'),
    path('templates/create/', views.notification_template_create, name='notification_template_form'),
    path('templates/<int:pk>/edit/', views.notification_template_edit, name='template_edit'),
    path('templates/<int:pk>/delete/', views.notification_template_delete, name='template_delete'),
]
