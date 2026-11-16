from django.urls import path

from . import views

app_name = "interviews"

urlpatterns = [
    path("", views.round_list, name="interview_list"),
    # Interview Rounds
    path("rounds/", views.round_list, name="round_list"),
    path("rounds/create/", views.round_create, name="round_create"),
    path("rounds/<int:pk>/update/", views.round_update, name="round_update"),
    path("rounds/<int:pk>/delete/", views.round_delete, name="round_delete"),

    # Schedules
    path("schedules/", views.interview_schedule_list, name="schedule_list"),
    path("schedules/create/", views.interview_schedule_create, name="schedule_create"),
    path("schedules/bulk-create/", views.interview_schedule_bulk_create, name="schedule_bulk_create"),

    # Results
    path("results/", views.interview_result_list, name="result_list"),
    path("results/enter/", views.interview_result_enter, name="result_enter"),
    path("results/<int:pk>/update/", views.interview_result_update, name="result_update"),

    # Student history
    path("history/", views.student_interview_history, name="student_history"),

    # Mock Interviews
    path("mock/", views.mock_interview_list, name="mock_list"),
    path("mock/create/", views.mock_interview_create, name="mock_create"),
    path("mock/<int:pk>/update/", views.mock_interview_update, name="mock_update"),
]
