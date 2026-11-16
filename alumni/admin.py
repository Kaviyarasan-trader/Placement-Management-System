from django.contrib import admin
from .models import AlumniProfile, AlumniEvent, AlumniFeedback


@admin.register(AlumniProfile)
class AlumniProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'department', 'passing_year', 'current_company', 'is_mentor')
    search_fields = ('user__first_name', 'current_company')
    list_filter = ('department', 'passing_year', 'is_mentor')


@admin.register(AlumniEvent)
class AlumniEventAdmin(admin.ModelAdmin):
    list_display = ('title', 'event_date', 'venue')
    list_filter = ('event_date',)


@admin.register(AlumniFeedback)
class AlumniFeedbackAdmin(admin.ModelAdmin):
    list_display = ('alumni', 'feedback_type', 'rating', 'created_at')
