from django.urls import path

from . import views

app_name = "resumes"

urlpatterns = [
    path("", views.resume_list, name="resume_list"),
    path("create/", views.resume_create, name="resume_create"),
    path("<int:pk>/edit/", views.resume_edit, name="resume_edit"),
    path("<int:pk>/preview/", views.resume_preview, name="resume_preview"),
    path("<int:pk>/download-pdf/", views.resume_download_pdf, name="resume_download_pdf"),
    path("<int:pk>/approve/", views.resume_approve, name="resume_approve"),
    path("<int:pk>/reject/", views.resume_reject, name="resume_reject"),
    path("<int:pk>/set-primary/", views.resume_set_primary, name="resume_set_primary"),
    path("<int:pk>/calculate-ats/", views.calculate_ats_score, name="calculate_ats_score"),
    path("templates/", views.resume_templates_list, name="resume_templates_list"),
]
