import logging
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Notification, NotificationLog

User = get_user_model()
logger = logging.getLogger(__name__)


def send_notification(user, title, message, notification_type='SYSTEM',
                      priority='MEDIUM', link='', created_by=None):
    """
    Helper function to send a notification to a user.
    Creates the notification record and the in-app log entry.
    Returns the created Notification object.
    """
    try:
        notification = Notification.objects.create(
            user=user,
            title=title,
            message=message,
            notification_type=notification_type,
            priority=priority,
            link=link if link else None,
            created_by=created_by,
        )

        NotificationLog.objects.create(
            notification=notification,
            channel='IN_APP',
            status='SENT',
            sent_at=timezone.now(),
        )

        logger.info(f"Notification sent to {user.email}: {title}")
        return notification

    except Exception as e:
        logger.error(f"Failed to send notification to {user.email}: {str(e)}")
        return None


def send_bulk_notification(users, title, message, notification_type='SYSTEM',
                           priority='MEDIUM', link='', created_by=None):
    """
    Send notifications to multiple users.
    Returns a tuple of (success_count, fail_count).
    """
    success_count = 0
    fail_count = 0

    for user in users:
        result = send_notification(
            user=user,
            title=title,
            message=message,
            notification_type=notification_type,
            priority=priority,
            link=link,
            created_by=created_by,
        )
        if result:
            success_count += 1
        else:
            fail_count += 1

    return success_count, fail_count


def get_unread_count(user):
    """Get the count of unread notifications for a user."""
    return Notification.objects.filter(user=user, is_read=False).count()


def mark_all_read(user):
    """Mark all notifications as read for a user."""
    now = timezone.now()
    count = Notification.objects.filter(
        user=user, is_read=False
    ).update(is_read=True, read_at=now)
    return count
