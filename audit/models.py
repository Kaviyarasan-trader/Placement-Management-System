from django.db import models
from django.conf import settings


class AuditLog(models.Model):
    ACTION_CHOICES = [
        ('CREATE', 'Create'),
        ('UPDATE', 'Update'),
        ('DELETE', 'Delete'),
        ('LOGIN', 'Login'),
        ('LOGOUT', 'Logout'),
        ('VIEW', 'View'),
        ('EXPORT', 'Export'),
        ('IMPORT', 'Import'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_logs'
    )
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    model_name = models.CharField(max_length=255)
    object_id = models.CharField(max_length=255, blank=True)
    object_repr = models.CharField(max_length=500, blank=True)
    old_data = models.JSONField(null=True, blank=True)
    new_data = models.JSONField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Audit Log'
        verbose_name_plural = 'Audit Logs'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['action']),
            models.Index(fields=['model_name']),
            models.Index(fields=['-timestamp']),
            models.Index(fields=['user', 'action']),
            models.Index(fields=['model_name', 'object_id']),
        ]

    def __str__(self):
        user_str = self.user.email if self.user else 'System'
        return f"{user_str} - {self.action} - {self.model_name} ({self.object_id})"

    @property
    def description(self):
        return self.object_repr

    @property
    def action_color(self):
        colors = {
            'CREATE': 'success',
            'UPDATE': 'primary',
            'DELETE': 'danger',
            'LOGIN': 'info',
            'LOGOUT': 'secondary',
            'VIEW': 'info',
            'EXPORT': 'warning',
            'IMPORT': 'warning',
        }
        return colors.get(self.action, 'secondary')

    def get_changes_dict(self):
        if not self.old_data or not self.new_data:
            return {}
        changes = {}
        all_keys = set(list(self.old_data.keys()) + list(self.new_data.keys()))
        for key in all_keys:
            old_val = self.old_data.get(key, '')
            new_val = self.new_data.get(key, '')
            if old_val != new_val:
                changes[key] = {'old': old_val, 'new': new_val}
        return changes

    def get_new_data_dict(self):
        return self.new_data or {}

    @classmethod
    def log(cls, user, action, model_name, object_id='',
            object_repr='', old_data=None, new_data=None,
            ip_address=None, user_agent=''):
        return cls.objects.create(
            user=user,
            action=action,
            model_name=model_name,
            object_id=str(object_id),
            object_repr=str(object_repr)[:500],
            old_data=old_data,
            new_data=new_data,
            ip_address=ip_address,
            user_agent=user_agent or '',
        )


class ActivityLog(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='audit_activity_logs'
    )
    activity_type = models.CharField(max_length=255)
    description = models.TextField()
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-timestamp']
        verbose_name = 'Activity Log'
        verbose_name_plural = 'Activity Logs'
        indexes = [
            models.Index(fields=['user']),
            models.Index(fields=['activity_type']),
            models.Index(fields=['-timestamp']),
        ]

    def __str__(self):
        user_str = self.user.email if self.user else 'System'
        return f"{user_str} - {self.activity_type} - {self.timestamp}"

    @classmethod
    def log(cls, user, activity_type, description, ip_address=None):
        return cls.objects.create(
            user=user,
            activity_type=activity_type,
            description=description,
            ip_address=ip_address,
        )
