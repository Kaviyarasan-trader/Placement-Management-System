from django.contrib import admin

from .models import (
    Student,
    SemesterMarks,
    StudentSkill,
    StudentProject,
    StudentCertification,
    StudentLanguage,
    StudentPlacementHistory,
    StudentArrearHistory,
)


class SemesterMarksInline(admin.TabularInline):
    model = SemesterMarks
    extra = 0
    fields = (
        "semester",
        "total_marks",
        "max_marks",
        "percentage",
        "sgpa",
        "cgpa",
        "result",
    )
    readonly_fields = ("total_marks", "max_marks", "percentage")


class StudentSkillInline(admin.TabularInline):
    model = StudentSkill
    extra = 0
    fields = ("skill_name", "proficiency", "years_of_experience", "certified")


class StudentProjectInline(admin.TabularInline):
    model = StudentProject
    extra = 0
    fields = ("title", "technologies", "start_date", "end_date", "is_ongoing")


class StudentCertificationInline(admin.TabularInline):
    model = StudentCertification
    extra = 0
    fields = (
        "name",
        "issuing_organization",
        "issue_date",
        "expiry_date",
        "credential_id",
    )


class StudentLanguageInline(admin.TabularInline):
    model = StudentLanguage
    extra = 0
    fields = ("language", "proficiency")


class StudentPlacementHistoryInline(admin.TabularInline):
    model = StudentPlacementHistory
    extra = 0
    fields = ("company_name", "designation", "package_lpa", "year_of_joining", "status")


class StudentArrearHistoryInline(admin.TabularInline):
    model = StudentArrearHistory
    extra = 0
    fields = ("semester", "arrear_count", "cleared_count", "standing_arrears")
    readonly_fields = ("standing_arrears",)


@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = (
        "register_number",
        "full_name_display",
        "department",
        "course",
        "year",
        "section",
        "is_active",
        "is_placement_eligible",
    )
    list_filter = (
        "department",
        "year",
        "section",
        "gender",
        "community",
        "is_active",
        "is_placement_eligible",
        "is_deleted",
    )
    search_fields = (
        "register_number",
        "roll_number",
        "user__first_name",
        "user__last_name",
        "user__email",
        "phone",
        "email",
    )
    readonly_fields = ("created_at", "updated_at")
    inlines = [
        SemesterMarksInline,
        StudentSkillInline,
        StudentProjectInline,
        StudentCertificationInline,
        StudentLanguageInline,
        StudentPlacementHistoryInline,
        StudentArrearHistoryInline,
    ]
    fieldsets = (
        (
            "User & Basic Info",
            {
                "fields": (
                    "user",
                    "register_number",
                    "roll_number",
                    "admission_date",
                    "date_of_birth",
                    "gender",
                    "blood_group",
                    "community",
                ),
            },
        ),
        (
            "Academic Info",
            {
                "fields": ("department", "course", "year", "section"),
            },
        ),
        (
            "Contact & Address",
            {
                "fields": (
                    "phone",
                    "alternate_phone",
                    "email",
                    "address_line1",
                    "address_line2",
                    "city",
                    "state",
                    "pincode",
                ),
            },
        ),
        (
            "Files",
            {
                "fields": ("profile_photo", "signature"),
                "classes": ("collapse",),
            },
        ),
        (
            "Status",
            {
                "fields": (
                    "is_active",
                    "is_placement_eligible",
                    "is_deleted",
                    "created_at",
                    "updated_at",
                ),
            },
        ),
    )

    def full_name_display(self, obj):
        return obj.user.get_full_name()

    full_name_display.short_description = "Name"
    full_name_display.admin_order_field = "user__first_name"

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("user", "department", "course", "year", "section")


@admin.register(SemesterMarks)
class SemesterMarksAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "semester",
        "total_marks",
        "max_marks",
        "percentage",
        "sgpa",
        "cgpa",
        "result",
    )
    list_filter = ("result", "semester")
    search_fields = (
        "student__register_number",
        "student__user__first_name",
        "student__user__last_name",
    )
    readonly_fields = ("created_at",)

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("student__user", "semester")


@admin.register(StudentSkill)
class StudentSkillAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "skill_name",
        "proficiency",
        "years_of_experience",
        "certified",
    )
    list_filter = ("proficiency", "certified")
    search_fields = (
        "student__register_number",
        "skill_name",
    )


@admin.register(StudentProject)
class StudentProjectAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "title",
        "technologies",
        "start_date",
        "end_date",
        "is_ongoing",
    )
    list_filter = ("is_ongoing",)
    search_fields = (
        "student__register_number",
        "title",
        "technologies",
    )


@admin.register(StudentCertification)
class StudentCertificationAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "name",
        "issuing_organization",
        "issue_date",
        "expiry_date",
        "credential_id",
    )
    list_filter = ("issuing_organization",)
    search_fields = (
        "student__register_number",
        "name",
        "issuing_organization",
        "credential_id",
    )


@admin.register(StudentLanguage)
class StudentLanguageAdmin(admin.ModelAdmin):
    list_display = ("student", "language", "proficiency")
    list_filter = ("proficiency",)
    search_fields = (
        "student__register_number",
        "language",
    )


@admin.register(StudentPlacementHistory)
class StudentPlacementHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "company_name",
        "designation",
        "package_lpa",
        "year_of_joining",
        "status",
    )
    list_filter = ("status", "year_of_joining")
    search_fields = (
        "student__register_number",
        "company_name",
        "designation",
    )


@admin.register(StudentArrearHistory)
class StudentArrearHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "student",
        "semester",
        "arrear_count",
        "cleared_count",
        "standing_arrears",
    )
    list_filter = ("semester",)
    search_fields = ("student__register_number",)
    readonly_fields = ("standing_arrears", "created_at")
