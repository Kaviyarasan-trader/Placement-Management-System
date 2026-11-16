from django.contrib import admin
from .models import AcademicYear, Department, Course, Year, Section, Semester, PlacementConfig


@admin.register(AcademicYear)
class AcademicYearAdmin(admin.ModelAdmin):
    list_display = ('year_name', 'start_date', 'end_date', 'is_current')
    list_filter = ('is_current',)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'hod', 'is_active')
    search_fields = ('name', 'code')
    list_filter = ('is_active',)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'department', 'course_type', 'duration_years')
    list_filter = ('course_type', 'department')


@admin.register(Year)
class YearAdmin(admin.ModelAdmin):
    list_display = ('name', 'course', 'year_number')
    list_filter = ('course',)


@admin.register(Section)
class SectionAdmin(admin.ModelAdmin):
    list_display = ('name', 'year', 'class_advisor', 'max_strength')
    list_filter = ('year',)


@admin.register(Semester)
class SemesterAdmin(admin.ModelAdmin):
    list_display = ('name', 'year', 'semester_number', 'is_current')


@admin.register(PlacementConfig)
class PlacementConfigAdmin(admin.ModelAdmin):
    list_display = ('academic_year', 'min_cgpa', 'max_standing_arrears', 'is_active')
    list_filter = ('is_active', 'academic_year')
