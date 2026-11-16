from django.contrib import admin
from .models import AuditLog, ActivityLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = [
        'timestamp', 'user', 'action', 'model_name',
        'object_id', 'ip_address'
    ]
    list_filter = [
        'action', 'model_name', 'timestamp', 'user'
    ]
    search_fields = [
        'user__email', 'user__first_name', 'user__last_name',
        'model_name', 'object_repr', 'object_id', 'ip_address'
    ]
    readonly_fields = [
        'user', 'action', 'model_name', 'object_id', 'object_repr',
        'old_data', 'new_data', 'ip_address', 'user_agent', 'timestamp'
    ]
    list_per_page = 50
    date_hierarchy = 'timestamp'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    fieldsets = (
        ('User Information', {
            'fields': ('user', 'ip_address', 'user_agent')
        }),
        ('Action Details', {
            'fields': ('action', 'model_name', 'object_id', 'object_repr')
        }),
        ('Data Changes', {
            'fields': ('old_data', 'new_data'),
            'classes': ('collapse',)
        }),
        ('Timestamp', {
            'fields': ('timestamp',)
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = [
        'timestamp', 'user', 'activity_type', 'description_short',
        'ip_address'
    ]
    list_filter = ['activity_type', 'timestamp']
    search_fields = [
        'user__email', 'activity_type', 'description', 'ip_address'
    ]
    readonly_fields = [
        'user', 'activity_type', 'description', 'ip_address', 'timestamp'
    ]
    list_per_page = 50
    date_hierarchy = 'timestamp'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def description_short(self, obj):
        if len(obj.description) > 100:
            return obj.description[:100] + '...'
        return obj.description
    description_short.short_description = 'Description'

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('user')


admin.site.site_header = 'KSR CDC ERP - Audit Administration'
admin.site.site_title = 'Audit Admin'
