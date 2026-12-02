import logging

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required

from .forms import BulkNotificationForm, NotificationForm, NotificationTemplateForm
from .models import Notification, NotificationTemplate
from .services import (
    can_send_notifications,
    get_allowed_recipient_groups,
    get_allowed_users_queryset,
    get_group_users_queryset,
    resolve_recipient_ids,
)
from .utils import send_bulk_notification

User = get_user_model()
logger = logging.getLogger(__name__)


# ------------------------------------------------------------------
# Helpers
# ------------------------------------------------------------------

def _sender_required(view_func):
    @login_required
    def _wrapped(request, *args, **kwargs):
        if not can_send_notifications(request.user):
            messages.error(request, 'You do not have permission to send notifications.')
            return redirect('notifications:notification_list')
        return view_func(request, *args, **kwargs)

    _wrapped.__name__ = view_func.__name__
    _wrapped.__doc__ = view_func.__doc__
    return _wrapped


def _recipient_payload(user, query=''):
    groups = get_allowed_recipient_groups(user)
    users_qs = get_allowed_users_queryset(user)
    if query:
        users_qs = users_qs.filter(
            Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
            | Q(email__icontains=query)
            | Q(role__icontains=query)
        )
    users_qs = users_qs[:100]
    users = []
    for u in users_qs:
        users.append(
            {
                'id': u.id,
                'name': u.get_full_name() or u.email,
                'username': getattr(u, 'username', '') or u.email,
                'email': u.email,
                'role': u.get_role_display(),
                'role_key': u.role,
            }
        )
    group_payload = []
    for g in groups:
        group_payload.append(
            {
                **g,
                'count': get_group_users_queryset(user, g['key']).count(),
            }
        )
    return {'groups': group_payload, 'users': users}


# ------------------------------------------------------------------
# Student / General User Views
# ------------------------------------------------------------------

@login_required
def notification_list(request):
    notifications = Notification.objects.filter(user=request.user).select_related('created_by')
    notification_type = request.GET.get('type', '')
    is_read = request.GET.get('is_read', request.GET.get('status', ''))
    search = request.GET.get('search', '')

    if notification_type:
        # support both old "type" and model notification_type
        notifications = notifications.filter(
            Q(notification_type=notification_type) | Q(notification_type__iexact=notification_type)
        )
    if is_read == 'true' or is_read == 'read':
        notifications = notifications.filter(is_read=True)
    elif is_read == 'false' or is_read == 'unread':
        notifications = notifications.filter(is_read=False)
    if search:
        notifications = notifications.filter(Q(title__icontains=search) | Q(message__icontains=search))

    paginator = Paginator(notifications.order_by('-created_at'), 20)
    page = request.GET.get('page')
    notifications_page = paginator.get_page(page)
    unread_count = Notification.objects.filter(user=request.user, is_read=False).count()

    context = {
        'notifications': notifications_page,
        'unread_count': unread_count,
        'notification_types': Notification.NOTIFICATION_TYPE_CHOICES,
        'selected_type': notification_type,
        'selected_is_read': is_read,
        'search': search,
        'can_send': can_send_notifications(request.user),
    }
    return render(request, 'notifications/notification_list.html', context)


@login_required
def notification_detail(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    if not notification.is_read:
        notification.is_read = True
        from django.utils import timezone

        notification.read_at = timezone.now()
        notification.save(update_fields=['is_read', 'read_at'])

    context = {'notification': notification, 'can_send': can_send_notifications(request.user)}
    return render(request, 'notifications/notification_detail.html', context)


@login_required
def notification_mark_read(request, pk=None):
    """Mark a notification as read. Supports pk URL and legacy POST id."""
    if pk is None:
        pk = request.POST.get('id') or request.GET.get('id')
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    if not notification.is_read:
        notification.is_read = True
        from django.utils import timezone

        notification.read_at = timezone.now()
        notification.save(update_fields=['is_read', 'read_at'])

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest' or request.content_type == 'application/json':
        unread = Notification.objects.filter(user=request.user, is_read=False).count()
        return JsonResponse({'status': 'ok', 'unread_count': unread})

    messages.success(request, 'Notification marked as read.')
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER')
    if next_url:
        return redirect(next_url)
    return redirect('notifications:notification_list')


@login_required
def notification_mark_all_read(request):
    from .utils import mark_all_read

    mark_all_read(request.user)

    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return JsonResponse({'status': 'ok', 'unread_count': 0})

    messages.success(request, 'All notifications marked as read.')
    next_url = request.GET.get('next') or request.META.get('HTTP_REFERER')
    if next_url:
        return redirect(next_url)
    return redirect('notifications:notification_list')


@login_required
def notification_delete(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)
    if request.method == 'POST':
        notification.delete()
        messages.success(request, 'Notification deleted.')
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'ok'})
        return redirect('notifications:notification_list')
    context = {'notification': notification}
    return render(request, 'notifications/notification_detail.html', context)


@login_required
def unread_count(request):
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return JsonResponse({'unread_count': count})


# ------------------------------------------------------------------
# Send Views (role-restricted)
# ------------------------------------------------------------------

@_sender_required
def notification_create(request):
    if request.method == 'POST':
        form = NotificationForm(request.POST, user=request.user)
        if form.is_valid():
            selected_users = list(form.cleaned_data.get('recipients').values_list('id', flat=True))
            selected_groups = form.cleaned_data.get('recipient_groups') or []
            recipient_ids, errors = resolve_recipient_ids(request.user, selected_users, selected_groups)
            if errors:
                for err in errors:
                    form.add_error(None, err)
            else:
                recipients = User.objects.filter(id__in=recipient_ids, is_active=True)
                success_count, fail_count = send_bulk_notification(
                    users=recipients,
                    title=form.cleaned_data['title'],
                    message=form.cleaned_data['message'],
                    notification_type=form.cleaned_data['notification_type'],
                    priority=form.cleaned_data['priority'],
                    link=form.cleaned_data.get('link', ''),
                    created_by=request.user,
                )
                if fail_count:
                    messages.warning(request, f'Notification sent to {success_count} user(s), {fail_count} failed.')
                else:
                    messages.success(request, f'Notification sent to {success_count} user(s).')
                return redirect('notifications:notification_list')
    else:
        form = NotificationForm(user=request.user)

    groups = get_allowed_recipient_groups(request.user)
    group_members = {}
    for g in groups:
        group_members[g['key']] = list(get_group_users_queryset(request.user, g['key']).values_list('id', flat=True))
    allowed_users = []
    for u in get_allowed_users_queryset(request.user):
        allowed_users.append({
            'id': u.id,
            'name': u.get_full_name() or u.email,
            'email': u.email,
            'role': u.get_role_display(),
            'role_key': u.role,
        })
    import json
    context = {
        'form': form,
        'recipient_groups': groups,
        'group_members_json': json.dumps(group_members),
        'allowed_users_json': json.dumps(allowed_users),
    }
    return render(request, 'notifications/notification_create.html', context)


@_sender_required
def notification_send_bulk(request):
    """Role-based bulk send (keeps old URL/name working)."""
    if request.method == 'POST':
        form = BulkNotificationForm(request.POST, user=request.user)
        if form.is_valid():
            selected_users = list(form.cleaned_data.get('recipients').values_list('id', flat=True))
            selected_groups = form.cleaned_data.get('recipient_groups') or []
            recipient_ids, errors = resolve_recipient_ids(request.user, selected_users, selected_groups)
            if errors:
                for err in errors:
                    form.add_error(None, err)
            else:
                recipients = User.objects.filter(id__in=recipient_ids, is_active=True)
                success_count, fail_count = send_bulk_notification(
                    users=recipients,
                    title=form.cleaned_data['title'],
                    message=form.cleaned_data['message'],
                    notification_type=form.cleaned_data['notification_type'],
                    priority=form.cleaned_data['priority'],
                    link=form.cleaned_data.get('link', ''),
                    created_by=request.user,
                )
                if fail_count:
                    messages.warning(request, f'Notification sent to {success_count} recipient(s), {fail_count} failed.')
                else:
                    messages.success(request, f'Notification sent to {success_count} recipient(s).')
                return redirect('notifications:notification_list')
    else:
        form = BulkNotificationForm(user=request.user)

    groups = get_allowed_recipient_groups(request.user)
    group_members = {}
    for g in groups:
        group_members[g['key']] = list(get_group_users_queryset(request.user, g['key']).values_list('id', flat=True))
    allowed_users = []
    for u in get_allowed_users_queryset(request.user):
        allowed_users.append({
            'id': u.id,
            'name': u.get_full_name() or u.email,
            'email': u.email,
            'role': u.get_role_display(),
            'role_key': u.role,
        })
    import json
    context = {
        'form': form,
        'recipient_groups': groups,
        'group_members_json': json.dumps(group_members),
        'allowed_users_json': json.dumps(allowed_users),
    }
    return render(request, 'notifications/notification_send_bulk.html', context)


@login_required
def recipient_search(request):
    if not can_send_notifications(request.user):
        return JsonResponse({'error': 'Permission denied'}, status=403)
    q = (request.GET.get('q') or '').strip()
    return JsonResponse(_recipient_payload(request.user, q))


# ------------------------------------------------------------------
# Template Views (Admin)
# ------------------------------------------------------------------

@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def notification_template_list(request):
    templates = NotificationTemplate.objects.all().order_by('-created_at')
    template_type = request.GET.get('type', '')
    search = request.GET.get('search', '')

    if template_type:
        templates = templates.filter(template_type=template_type)
    if search:
        templates = templates.filter(Q(name__icontains=search) | Q(subject__icontains=search))

    paginator = Paginator(templates, 20)
    page = request.GET.get('page')
    templates_page = paginator.get_page(page)

    context = {
        'templates': templates_page,
        'template_types': NotificationTemplate.TEMPLATE_TYPE_CHOICES,
        'selected_type': template_type,
        'search': search,
    }
    return render(request, 'notifications/notification_template_list.html', context)


@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def notification_template_create(request):
    if request.method == 'POST':
        form = NotificationTemplateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Notification template created successfully.')
            return redirect('notifications:template_list')
    else:
        form = NotificationTemplateForm()

    context = {'form': form, 'action': 'Create'}
    return render(request, 'notifications/notification_template_form.html', context)


@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def notification_template_edit(request, pk):
    template = get_object_or_404(NotificationTemplate, pk=pk)

    if request.method == 'POST':
        form = NotificationTemplateForm(request.POST, instance=template)
        if form.is_valid():
            form.save()
            messages.success(request, 'Notification template updated successfully.')
            return redirect('notifications:template_list')
    else:
        form = NotificationTemplateForm(instance=template)

    context = {'form': form, 'template': template, 'action': 'Edit'}
    return render(request, 'notifications/notification_template_form.html', context)


@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def notification_template_delete(request, pk):
    template = get_object_or_404(NotificationTemplate, pk=pk)

    if request.method == 'POST':
        template.delete()
        messages.success(request, 'Notification template deleted successfully.')
        return redirect('notifications:template_list')

    return render(request, 'notifications/notification_template_delete.html', {'template': template})
