from django.urls import path

from . import views

app_name = "students"

urlpatterns = [
    path("", views.student_list, name="student_list"),
    path("search/", views.student_search, name="student_search"),
    path("create/", views.student_create, name="student_create"),
    path("import/", views.student_import, name="student_import"),
    path("export/", views.student_export, name="student_export"),
    path("api/sections/", views.api_sections_by_dept, name="api_sections_by_dept"),
    path("profile/", views.student_profile_view, name="student_profile"),
    path("<int:pk>/", views.student_detail, name="student_detail"),
    path("<int:pk>/edit/", views.student_update, name="student_update"),
    path("<int:pk>/delete/", views.student_delete, name="student_delete"),
    path("<int:pk>/confirm-delete/", views.student_confirm_delete, name="student_confirm_delete"),
    path("delete-all/", views.student_delete_all, name="student_delete_all"),
    path(
        "<int:student_pk>/marks/",
        views.semester_marks_list,
        name="semester_marks_list",
    ),
    path(
        "<int:student_pk>/marks/create/",
        views.semester_marks_create,
        name="semester_marks_create",
    ),
    path(
        "<int:student_pk>/marks/<int:pk>/edit/",
        views.semester_marks_update,
        name="semester_marks_update",
    ),
    path(
        "<int:student_pk>/skills/",
        views.student_skills_list,
        name="student_skills_list",
    ),
    path(
        "<int:student_pk>/skills/add/",
        views.student_skill_add,
        name="student_skill_add",
    ),
    path(
        "<int:student_pk>/skills/<int:pk>/confirm-delete/",
        views.student_skill_confirm_delete,
        name="student_skill_confirm_delete",
    ),
    path(
        "<int:student_pk>/skills/<int:pk>/delete/",
        views.student_skill_delete,
        name="student_skill_delete",
    ),
    path(
        "<int:student_pk>/projects/",
        views.student_projects_list,
        name="student_projects_list",
    ),
    path(
        "<int:student_pk>/projects/add/",
        views.student_project_add,
        name="student_project_add",
    ),
    path(
        "<int:student_pk>/certifications/",
        views.student_certifications_list,
        name="student_certifications_list",
    ),
    path(
        "<int:student_pk>/certifications/add/",
        views.student_certification_add,
        name="student_certification_add",
    ),
]
