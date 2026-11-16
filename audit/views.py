import csv
from datetime import datetime

from django.shortcuts import render, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone

from .models import AuditLog, ActivityLog


def admin_required(view_func):
    """Decorator to restrict view access to admin/superuser only."""
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login
            return redirect_to_login(request.get_full_path())
        if not (request.user.is_staff or request.user.is_superuser):
            from django.contrib import messages
            from django.shortcuts import redirect
            messages.error(request, 'You do not have permission to access this page.')
            return redirect('dashboard:main')
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def audit_log_list(request):
    logs = AuditLog.objects.select_related('user').all()

    user_id = request.GET.get('user', '')
    action = request.GET.get('action', '')
    model_name = request.GET.get('model', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    search = request.GET.get('search', '')

    if user_id:
        logs = logs.filter(user_id=user_id)
    if action:
        logs = logs.filter(action=action)
    if model_name:
        logs = logs.filter(model_name__icontains=model_name)
    if date_from:
        try:
            date_from_parsed = datetime.strptime(date_from, '%Y-%m-%d')
            logs = logs.filter(timestamp__date__gte=date_from_parsed)
        except ValueError:
            pass
    if date_to:
        try:
            date_to_parsed = datetime.strptime(date_to, '%Y-%m-%d')
            logs = logs.filter(timestamp__date__lte=date_to_parsed)
        except ValueError:
            pass
    if search:
        logs = logs.filter(
            Q(object_repr__icontains=search) |
            Q(ip_address__icontains=search) |
            Q(model_name__icontains=search)
        )

    from django.contrib.auth import get_user_model
    User = get_user_model()
    users = User.objects.filter(audit_logs__isnull=False).distinct()

    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    now = timezone.now()
    today = now.date()
    thirty_days_ago = now - timezone.timedelta(days=30)

    total_logs_count = AuditLog.objects.count()
    today_logs = AuditLog.objects.filter(timestamp__date=today).count()
    active_users = AuditLog.objects.filter(timestamp__date=today, user__isnull=False).values('user').distinct().count()
    delete_count = AuditLog.objects.filter(action='DELETE', timestamp__date__gte=thirty_days_ago).count()

    context = {
        'page_obj': page_obj,
        'users': users,
        'action_choices': AuditLog.ACTION_CHOICES,
        'filters': {
            'user': user_id,
            'action': action,
            'model': model_name,
            'date_from': date_from,
            'date_to': date_to,
            'search': search,
        },
        'total_count': logs.count(),
        'total_logs': total_logs_count,
        'today_logs': today_logs,
        'active_users': active_users,
        'delete_count': delete_count,
    }
    return render(request, 'audit/audit_log_list.html', context)


@admin_required
def audit_log_detail(request, pk):
    log = get_object_or_404(
        AuditLog.objects.select_related('user'), pk=pk
    )

    context = {
        'log': log,
    }
    return render(request, 'audit/audit_log_detail.html', context)


@admin_required
def activity_log_list(request):
    logs = ActivityLog.objects.select_related('user').all()

    user_id = request.GET.get('user', '')
    activity_type = request.GET.get('type', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    search = request.GET.get('search', '')

    if user_id:
        logs = logs.filter(user_id=user_id)
    if activity_type:
        logs = logs.filter(activity_type__icontains=activity_type)
    if date_from:
        try:
            date_from_parsed = datetime.strptime(date_from, '%Y-%m-%d')
            logs = logs.filter(timestamp__date__gte=date_from_parsed)
        except ValueError:
            pass
    if date_to:
        try:
            date_to_parsed = datetime.strptime(date_to, '%Y-%m-%d')
            logs = logs.filter(timestamp__date__lte=date_to_parsed)
        except ValueError:
            pass
    if search:
        logs = logs.filter(
            Q(description__icontains=search) |
            Q(activity_type__icontains=search) |
            Q(ip_address__icontains=search)
        )

    from django.contrib.auth import get_user_model
    User = get_user_model()
    users = User.objects.filter(audit_activity_logs__isnull=False).distinct()

    paginator = Paginator(logs, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    now = timezone.now()
    today = now.date()

    total_activities = ActivityLog.objects.count()
    today_activities = ActivityLog.objects.filter(timestamp__date=today).count()
    online_users = ActivityLog.objects.filter(
        timestamp__date=today, user__isnull=False
    ).values('user').distinct().count()

    context = {
        'page_obj': page_obj,
        'users': users,
        'filters': {
            'user': user_id,
            'type': activity_type,
            'date_from': date_from,
            'date_to': date_to,
            'search': search,
        },
        'total_count': logs.count(),
        'total_activities': total_activities,
        'today_activities': today_activities,
        'online_users': online_users,
    }
    return render(request, 'audit/activity_log_list.html', context)


@admin_required
def export_audit_logs(request):
    log_type = request.GET.get('type', 'audit')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')

    response = HttpResponse(content_type='text/csv')
    timestamp_str = timezone.now().strftime('%Y%m%d_%H%M%S')
    response['Content-Disposition'] = (
        f'attachment; filename="audit_logs_{timestamp_str}.csv"'
    )

    writer = csv.writer(response)

    if log_type == 'activity':
        writer.writerow([
            'ID', 'User', 'Activity Type', 'Description',
            'IP Address', 'Timestamp'
        ])

        logs = ActivityLog.objects.select_related('user').all()

        if date_from:
            try:
                date_from_parsed = datetime.strptime(date_from, '%Y-%m-%d')
                logs = logs.filter(timestamp__date__gte=date_from_parsed)
            except ValueError:
                pass
        if date_to:
            try:
                date_to_parsed = datetime.strptime(date_to, '%Y-%m-%d')
                logs = logs.filter(timestamp__date__lte=date_to_parsed)
            except ValueError:
                pass

        for log in logs.iterator():
            writer.writerow([
                log.id,
                log.user.email if log.user else 'System',
                log.activity_type,
                log.description,
                log.ip_address or '',
                log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            ])
    else:
        writer.writerow([
            'ID', 'User', 'Action', 'Model', 'Object ID',
            'Object Repr', 'IP Address', 'User Agent', 'Timestamp'
        ])

        logs = AuditLog.objects.select_related('user').all()

        if date_from:
            try:
                date_from_parsed = datetime.strptime(date_from, '%Y-%m-%d')
                logs = logs.filter(timestamp__date__gte=date_from_parsed)
            except ValueError:
                pass
        if date_to:
            try:
                date_to_parsed = datetime.strptime(date_to, '%Y-%m-%d')
                logs = logs.filter(timestamp__date__lte=date_to_parsed)
            except ValueError:
                pass

        for log in logs.iterator():
            writer.writerow([
                log.id,
                log.user.email if log.user else 'System',
                log.get_action_display(),
                log.model_name,
                log.object_id,
                log.object_repr,
                log.ip_address or '',
                log.user_agent,
                log.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            ])

    return response


@admin_required
def audit_stats(request):
    """API endpoint for audit statistics."""
    from django.db.models import Count
    from datetime import timedelta

    now = timezone.now()
    last_7_days = now - timedelta(days=7)
    last_30_days = now - timedelta(days=30)

    actions_last_7 = (
        AuditLog.objects
        .filter(timestamp__gte=last_7_days)
        .values('action')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    actions_last_30 = (
        AuditLog.objects
        .filter(timestamp__gte=last_30_days)
        .values('action')
        .annotate(count=Count('id'))
        .order_by('-count')
    )

    top_users = (
        AuditLog.objects
        .filter(timestamp__gte=last_30_days, user__isnull=False)
        .values('user__email')
        .annotate(count=Count('id'))
        .order_by('-count')[:10]
    )

    top_models = (
        AuditLog.objects
        .filter(timestamp__gte=last_30_days)
        .values('model_name')
        .annotate(count=Count('id'))
        .order_by('-count')[:10]
    )

    context = {
        'actions_last_7': list(actions_last_7),
        'actions_last_30': list(actions_last_30),
        'top_users': list(top_users),
        'top_models': list(top_models),
        'total_logs': AuditLog.objects.count(),
        'total_activities': ActivityLog.objects.count(),
    }

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse(context)

    return render(request, 'audit/audit_stats.html', context)
