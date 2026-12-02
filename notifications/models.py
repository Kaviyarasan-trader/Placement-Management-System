from django.db import models
from django.conf import settings
from django.utils import timezone


class NotificationTemplate(models.Model):
    TEMPLATE_TYPE_CHOICES = [
        ('EMAIL', 'Email'),
        ('SMS', 'SMS'),
        ('WHATSAPP', 'WhatsApp'),
        ('IN_APP', 'In-App'),
    ]

    name = models.CharField(max_length=200)
    template_type = models.CharField(max_length=20, choices=TEMPLATE_TYPE_CHOICES)
    subject = models.CharField(max_length=255, blank=True)
    body_template = models.TextField(
        help_text='Use placeholders like {user_name}, {company_name}, {date}, {time} etc.'
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notification Template'
        verbose_name_plural = 'Notification Templates'

    def __str__(self):
        return f"{self.name} ({self.get_template_type_display()})"

    def render(self, context=None):
        if context is None:
            context = {}
        rendered_subject = self.subject
        rendered_body = self.body_template
        for key, value in context.items():
            placeholder = '{' + key + '}'
            rendered_subject = rendered_subject.replace(placeholder, str(value))
            rendered_body = rendered_body.replace(placeholder, str(value))
        return rendered_subject, rendered_body


class Notification(models.Model):
    NOTIFICATION_TYPE_CHOICES = [
        ('PLACEMENT', 'Placement'),
        ('TRAINING', 'Training'),
        ('INTERNSHIP', 'Internship'),
        ('ACADEMIC', 'Academic'),
        ('SYSTEM', 'System'),
        ('REMINDER', 'Reminder'),
        ('ALERT', 'Alert'),
    ]

    PRIORITY_CHOICES = [
        ('LOW', 'Low'),
        ('MEDIUM', 'Medium'),
        ('HIGH', 'High'),
        ('URGENT', 'Urgent'),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    title = models.CharField(max_length=255)
    message = models.TextField()
    notification_type = models.CharField(
        max_length=20,
        choices=NOTIFICATION_TYPE_CHOICES,
        default='SYSTEM'
    )
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default='MEDIUM'
    )
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    link = models.URLField(blank=True, null=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='created_notifications'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        indexes = [
            models.Index(fields=['user', 'is_read']),
            models.Index(fields=['notification_type']),
            models.Index(fields=['-created_at']),
            models.Index(fields=['priority']),
        ]

    def __str__(self):
        return f"{self.title} -> {self.user.email}"

    @property
    def sender(self):
        return self.created_by

    @property
    def url(self):
        return self.link or f"/notifications/{self.pk}/"

    @property
    def icon(self):
        icons = {
            "INFO": "info-circle",
            "SUCCESS": "check-circle",
            "WARNING": "exclamation-triangle",
            "ERROR": "times-circle",
            "PLACEMENT": "briefcase",
            "TRAINING": "chalkboard-teacher",
            "EVENT": "calendar-alt",
            "SYSTEM": "bell",
        }
        return icons.get(self.notification_type, "info-circle")

    @property
    def type(self):
        return (self.notification_type or "INFO").lower()

    def mark_as_read(self):
        if not self.is_read:
            self.is_read = True
            self.read_at = timezone.now()
            self.save(update_fields=['is_read', 'read_at'])


class NotificationLog(models.Model):
    CHANNEL_CHOICES = [
        ('EMAIL', 'Email'),
        ('SMS', 'SMS'),
        ('WHATSAPP', 'WhatsApp'),
        ('IN_APP', 'In-App'),
    ]

    STATUS_CHOICES = [
        ('SENT', 'Sent'),
        ('FAILED', 'Failed'),
        ('PENDING', 'Pending'),
    ]

    notification = models.ForeignKey(
        Notification,
        on_delete=models.CASCADE,
        related_name='logs'
    )
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    sent_at = models.DateTimeField(null=True, blank=True)
    error_message = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Notification Log'
        verbose_name_plural = 'Notification Logs'

    def __str__(self):
        return f"{self.notification.title} - {self.channel} ({self.status})"
