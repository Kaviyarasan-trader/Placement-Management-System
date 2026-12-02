from django.urls import path

from . import views

app_name = "resumes"

urlpatterns = [
    path("", views.resume_list, name="resume_list"),
    path("create/", views.resume_create, name="resume_create"),
    path("live-preview/", views.resume_live_preview, name="resume_live_preview"),
    path("templates/", views.resume_templates_list, name="resume_templates_list"),
    path("<int:pk>/edit/", views.resume_edit, name="resume_edit"),
    path("<int:pk>/preview/", views.resume_preview, name="resume_preview"),
    path("<int:pk>/document/", views.resume_document, name="resume_document"),
    path("<int:pk>/download-pdf/", views.resume_download_pdf, name="resume_download_pdf"),
    path("<int:pk>/duplicate/", views.resume_duplicate, name="resume_duplicate"),
    path("<int:pk>/rename/", views.resume_rename, name="resume_rename"),
    path("<int:pk>/delete/", views.resume_delete, name="resume_delete"),
    path("<int:pk>/approve/", views.resume_approve, name="resume_approve"),
    path("<int:pk>/reject/", views.resume_reject, name="resume_reject"),
    path("<int:pk>/set-primary/", views.resume_set_primary, name="resume_set_primary"),
    path("<int:pk>/calculate-ats/", views.calculate_ats_score, name="calculate_ats_score"),
]
