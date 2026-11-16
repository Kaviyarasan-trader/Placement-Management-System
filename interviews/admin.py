from django.contrib import admin

from .models import InterviewResult, InterviewRound, InterviewSchedule, MockInterview


@admin.register(InterviewRound)
class InterviewRoundAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "drive",
        "round_type",
        "date",
        "start_time",
        "end_time",
        "venue",
        "max_marks",
        "passing_marks",
        "created_at",
    )
    list_filter = ("round_type", "date", "drive")
    search_fields = ("name", "drive__company__name", "venue", "interviewer_name")
    raw_id_fields = ("drive",)
    readonly_fields = ("created_at",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("drive", "drive__company")


@admin.register(InterviewResult)
class InterviewResultAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "round",
        "marks_obtained",
        "status",
        "time_taken",
        "updated_at",
    )
    list_filter = ("status", "round__round_type", "round__drive")
    search_fields = (
        "student__user__first_name",
        "student__user__last_name",
        "student__register_number",
        "round__name",
    )
    raw_id_fields = ("round", "student")
    readonly_fields = ("created_at", "updated_at")
    list_editable = ("status", "marks_obtained")

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related(
            "round", "student", "student__user", "round__drive"
        )


@admin.register(InterviewSchedule)
class InterviewScheduleAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "round",
        "drive",
        "scheduled_date",
        "scheduled_time",
        "venue",
        "status",
        "notification_sent",
        "created_at",
    )
    list_filter = ("status", "scheduled_date", "notification_sent")
    search_fields = (
        "student__user__first_name",
        "student__user__last_name",
        "student__register_number",
        "venue",
    )
    raw_id_fields = ("drive", "student", "round")
    readonly_fields = ("created_at",)
    list_editable = ("status", "notification_sent")

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("drive", "student", "student__user", "round")


@admin.register(MockInterview)
class MockInterviewAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "title",
        "interview_type",
        "conducted_by",
        "date",
        "duration_minutes",
        "score",
        "created_at",
    )
    list_filter = ("interview_type", "date")
    search_fields = (
        "student__user__first_name",
        "student__user__last_name",
        "student__register_number",
        "title",
        "conducted_by",
    )
    raw_id_fields = ("student",)
    readonly_fields = ("created_at",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("student", "student__user")
