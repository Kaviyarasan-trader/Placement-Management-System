from django.contrib import admin
from django.utils import timezone
from .models import NotificationTemplate, Notification, NotificationLog


@admin.register(NotificationTemplate)
class NotificationTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'template_type', 'subject', 'is_active', 'created_at']
    list_filter = ['template_type', 'is_active', 'created_at']
    search_fields = ['name', 'subject', 'body_template']
    readonly_fields = ['created_at', 'updated_at']
    list_editable = ['is_active']
    list_per_page = 25

    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'template_type', 'is_active')
        }),
        ('Template Content', {
            'fields': ('subject', 'body_template'),
            'description': 'Use placeholders like {user_name}, {company_name}, {date} etc.'
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = [
        'title', 'user', 'notification_type', 'priority',
        'is_read', 'created_at'
    ]
    list_filter = [
        'notification_type', 'priority', 'is_read',
        'created_at', 'created_by'
    ]
    search_fields = ['title', 'message', 'user__email', 'user__first_name', 'user__last_name']
    readonly_fields = ['read_at', 'created_at']
    raw_id_fields = ['user', 'created_by']
    list_per_page = 25
    date_hierarchy = 'created_at'

    fieldsets = (
        ('Notification Details', {
            'fields': ('user', 'title', 'message')
        }),
        ('Classification', {
            'fields': ('notification_type', 'priority', 'link')
        }),
        ('Status', {
            'fields': ('is_read', 'read_at')
        }),
        ('Meta', {
            'fields': ('created_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )

    actions = ['mark_as_read', 'mark_as_unread', 'send_reminder']

    @admin.action(description='Mark selected notifications as read')
    def mark_as_read(self, request, queryset):
        count = queryset.filter(is_read=False).update(
            is_read=True,
            read_at=timezone.now()
        )
        self.message_user(request, f'{count} notifications marked as read.')

    @admin.action(description='Mark selected notifications as unread')
    def mark_as_unread(self, request, queryset):
        count = queryset.filter(is_read=True).update(
            is_read=False,
            read_at=None
        )
        self.message_user(request, f'{count} notifications marked as unread.')

    @admin.action(description='Send reminder for selected notifications')
    def send_reminder(self, request, queryset):
        from notifications.utils import send_notification
        count = 0
        for notification in queryset.select_related('user'):
            send_notification(
                user=notification.user,
                title=f"Reminder: {notification.title}",
                message=f"Reminder for: {notification.message}",
                notification_type=notification.notification_type,
                priority='HIGH',
                created_by=request.user
            )
            count += 1
        self.message_user(request, f'{count} reminders sent.')


@admin.register(NotificationLog)
class NotificationLogAdmin(admin.ModelAdmin):
    list_display = [
        'notification', 'channel', 'status', 'sent_at', 'created_at'
    ]
    list_filter = ['channel', 'status', 'sent_at', 'created_at']
    search_fields = [
        'notification__title', 'notification__user__email', 'error_message'
    ]
    readonly_fields = ['created_at']
    raw_id_fields = ['notification']
    list_per_page = 25
    date_hierarchy = 'created_at'

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


admin.site.site_header = 'KSR CDC ERP - Notifications Administration'
admin.site.site_title = 'Notifications Admin'
