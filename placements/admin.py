from django.contrib import admin
from .models import PlacementDrive, PlacementRegistration, EligibleStudent, PlacementApplication, PlacementResult


@admin.register(PlacementDrive)
class PlacementDriveAdmin(admin.ModelAdmin):
    list_display = ('title', 'company', 'drive_date', 'status', 'package_min', 'package_max')
    list_filter = ('status', 'company')
    search_fields = ('title', 'company__name')


@admin.register(PlacementRegistration)
class PlacementRegistrationAdmin(admin.ModelAdmin):
    list_display = ('student', 'drive', 'status', 'registered_at')
    list_filter = ('status',)


@admin.register(EligibleStudent)
class EligibleStudentAdmin(admin.ModelAdmin):
    list_display = ('student', 'drive', 'is_eligible', 'auto_generated')


@admin.register(PlacementApplication)
class PlacementApplicationAdmin(admin.ModelAdmin):
    list_display = ('student', 'drive', 'status', 'applied_at')
    list_filter = ('status',)


@admin.register(PlacementResult)
class PlacementResultAdmin(admin.ModelAdmin):
    list_display = ('student', 'drive', 'result', 'package_offered', 'is_accepted')
    list_filter = ('result', 'is_accepted')
