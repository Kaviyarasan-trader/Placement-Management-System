def global_context_processor(request):
    context = {
        'unread_notification_count': 0,
        'notifications': [],
        'current_academic_year': None,
    }
    if request.user.is_authenticated:
        try:
            from notifications.models import Notification

            qs = Notification.objects.filter(user=request.user)
            context['unread_notification_count'] = qs.filter(is_read=False).count()
            context['notifications'] = list(qs.order_by('-created_at')[:5])
        except Exception:
            pass
        try:
            from academics.models import AcademicYear

            context['current_academic_year'] = AcademicYear.objects.filter(is_current=True).first()
        except Exception:
            pass
    return context
