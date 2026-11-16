from django.contrib import admin

from .models import Resume, ResumeTemplate, ResumeVersion


@admin.register(ResumeTemplate)
class ResumeTemplateAdmin(admin.ModelAdmin):
    list_display = ("name", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "description")
    list_editable = ("is_active",)


class ResumeVersionInline(admin.TabularInline):
    model = ResumeVersion
    extra = 0
    readonly_fields = ("version_number", "data_snapshot", "pdf_file", "created_at")


@admin.register(Resume)
class ResumeAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "student",
        "version",
        "is_primary",
        "is_approved",
        "ats_score",
        "approved_by",
        "updated_at",
    )
    list_filter = ("is_approved", "is_primary", "template")
    search_fields = (
        "title",
        "student__user__first_name",
        "student__user__last_name",
        "student__register_number",
    )
    readonly_fields = ("created_at", "updated_at")
    raw_id_fields = ("student", "template", "approved_by")
    inlines = [ResumeVersionInline]
    list_editable = ("is_approved", "is_primary")

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("student", "student__user", "template", "approved_by")


@admin.register(ResumeVersion)
class ResumeVersionAdmin(admin.ModelAdmin):
    list_display = ("resume", "version_number", "created_at")
    list_filter = ("version_number",)
    search_fields = ("resume__title", "resume__student__user__first_name")
    raw_id_fields = ("resume",)
    readonly_fields = ("created_at",)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("resume", "resume__student", "resume__student__user")
