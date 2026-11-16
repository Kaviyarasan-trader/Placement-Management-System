def global_context_processor(request):
    context = {
        'unread_notification_count': 0,
        'current_academic_year': None,
    }
    if request.user.is_authenticated:
        try:
            from notifications.models import Notification
            context['unread_notification_count'] = Notification.objects.filter(
                user=request.user, is_read=False
            ).count()
        except Exception:
            pass
        try:
            from academics.models import AcademicYear
            context['current_academic_year'] = AcademicYear.objects.filter(is_current=True).first()
        except Exception:
            pass
    return context
