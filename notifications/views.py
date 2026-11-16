import secrets
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.admin.views.decorators import staff_member_required
from accounts.decorators import role_required
from django.contrib import messages
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q
from django.utils import timezone
from django.contrib.auth import get_user_model

from .models import Notification, NotificationTemplate, NotificationLog
from .forms import NotificationForm, BulkNotificationForm, NotificationTemplateForm
from .utils import send_notification, send_bulk_notification, mark_all_read

User = get_user_model()


# ─────────────────────────────────────────────
# Student / General User Views
# ─────────────────────────────────────────────

@login_required
def notification_list(request):
    notifications = Notification.objects.filter(user=request.user)
    notification_type = request.GET.get('type', '')
    priority = request.GET.get('priority', '')
    status = request.GET.get('status', '')

    if notification_type:
        notifications = notifications.filter(notification_type=notification_type)
    if priority:
        notifications = notifications.filter(priority=priority)
    if status == 'unread':
        notifications = notifications.filter(is_read=False)
    elif status == 'read':
        notifications = notifications.filter(is_read=True)

    paginator = Paginator(notifications, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    unread_count = notifications.filter(is_read=False).count()

    context = {
        'page_obj': page_obj,
        'unread_count': unread_count,
        'total_count': notifications.count(),
        'notification_type_choices': Notification.NOTIFICATION_TYPE_CHOICES,
        'priority_choices': Notification.PRIORITY_CHOICES,
        'current_type': notification_type,
        'current_priority': priority,
        'current_status': status,
    }
    return render(request, 'notifications/notification_list.html', context)


@login_required
def notification_detail(request, pk):
    notification = get_object_or_404(Notification, pk=pk, user=request.user)

    if not notification.is_read:
        notification.mark_as_read()

    context = {
        'notification': notification,
    }
    return render(request, 'notifications/notification_detail.html', context)


@login_required
def notification_mark_all_read(request):
    if request.method == 'POST':
        count = mark_all_read(request.user)
        messages.success(request, f'{count} notifications marked as read.')

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'success', 'count': count})

    return redirect('notifications:notification_list')


# ─────────────────────────────────────────────
# Admin / Staff Views
# ─────────────────────────────────────────────

@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def notification_create(request):
    if request.method == 'POST':
        form = NotificationForm(request.POST)
        if form.is_valid():
            recipients = form.cleaned_data['recipients']
            send_all_students = form.cleaned_data['send_to_all_students']
            send_all_faculty = form.cleaned_data['send_to_all_faculty']

            title = form.cleaned_data['title']
            message = form.cleaned_data['message']
            notification_type = form.cleaned_data['notification_type']
            priority = form.cleaned_data['priority']
            link = form.cleaned_data.get('link', '')

            target_users = list(recipients)

            if send_all_students:
                students = User.objects.filter(
                    is_active=True,
                    role='STUDENT'
                )
                target_users.extend(students)

            if send_all_faculty:
                faculty = User.objects.filter(
                    is_active=True,
                    role__in=['CLASS_ADVISOR', 'HOD', 'PLACEMENT_OFFICER']
                )
                target_users.extend(faculty)

            unique_users = list({u.id: u for u in target_users}.values())

            success_count, fail_count = send_bulk_notification(
                users=unique_users,
                title=title,
                message=message,
                notification_type=notification_type,
                priority=priority,
                link=link,
                created_by=request.user,
            )

            messages.success(
                request,
                f'Notification sent to {success_count} users. '
                f'{fail_count} failed.'
            )
            return redirect('notifications:notification_list')
    else:
        form = NotificationForm()

    context = {
        'form': form,
    }
    return render(request, 'notifications/notification_create.html', context)


@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def notification_send_bulk(request):
    if request.method == 'POST':
        form = BulkNotificationForm(request.POST)
        if form.is_valid():
            broadcast_to = form.cleaned_data['broadcast_to']
            title = form.cleaned_data['title']
            message = form.cleaned_data['message']
            notification_type = form.cleaned_data['notification_type']
            priority = form.cleaned_data['priority']
            link = form.cleaned_data.get('link', '')

            target_users = User.objects.filter(is_active=True)

            if broadcast_to == 'STUDENTS':
                target_users = target_users.filter(role='STUDENT')
            elif broadcast_to == 'FACULTY':
                target_users = target_users.filter(
                    role__in=['CLASS_ADVISOR', 'HOD', 'PLACEMENT_OFFICER']
                )
            elif broadcast_to == 'DEPARTMENT':
                dept = form.cleaned_data['department']
                target_users = target_users.filter(department__name__icontains=dept)
            elif broadcast_to == 'YEAR':
                year = form.cleaned_data['passing_year']
                target_users = target_users.filter(passing_year=year)

            success_count, fail_count = send_bulk_notification(
                users=target_users,
                title=title,
                message=message,
                notification_type=notification_type,
                priority=priority,
                link=link,
                created_by=request.user,
            )

            messages.success(
                request,
                f'Bulk notification sent to {success_count} users. '
                f'{fail_count} failed.'
            )
            return redirect('notifications:notification_list')
    else:
        form = BulkNotificationForm()

    context = {
        'form': form,
    }
    return render(request, 'notifications/notification_send_bulk.html', context)


# ─────────────────────────────────────────────
# Notification Templates
# ─────────────────────────────────────────────

@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def notification_template_list(request):
    templates = NotificationTemplate.objects.all()

    template_type = request.GET.get('type', '')
    if template_type:
        templates = templates.filter(template_type=template_type)

    paginator = Paginator(templates, 25)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'page_obj': page_obj,
        'template_type_choices': NotificationTemplate.TEMPLATE_TYPE_CHOICES,
        'current_type': template_type,
    }
    return render(request, 'notifications/template_list.html', context)


@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def notification_template_create(request):
    if request.method == 'POST':
        form = NotificationTemplateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Notification template created successfully.')
            return redirect('notifications:template_list')
    else:
        form = NotificationTemplateForm()

    context = {
        'form': form,
    }
    return render(request, 'notifications/template_create.html', context)


@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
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

    context = {
        'form': form,
        'template': template,
    }
    return render(request, 'notifications/template_edit.html', context)


@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def notification_template_delete(request, pk):
    template = get_object_or_404(NotificationTemplate, pk=pk)
    session_key = f"template_delete_{pk}"

    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('notifications:template_delete', pk=pk)
        request.session.pop(session_key, None)
        template.delete()
        messages.success(request, 'Notification template deleted successfully.')
        return redirect('notifications:template_list')

    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    context = {
        'template': template,
        'confirm_code': code,
    }
    return render(request, 'notifications/template_delete.html', context)


# ─────────────────────────────────────────────
# API-style Views
# ─────────────────────────────────────────────

@login_required
def unread_count(request):
    count = Notification.objects.filter(
        user=request.user, is_read=False
    ).count()
    return JsonResponse({'unread_count': count})


@login_required
def notification_mark_read(request, pk):
    if request.method == 'POST':
        notification = get_object_or_404(
            Notification, pk=pk, user=request.user
        )
        notification.mark_as_read()

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'success'})

    return redirect('notifications:notification_detail', pk=pk)


@login_required
def notification_delete(request, pk):
    if request.method == 'POST':
        notification = get_object_or_404(
            Notification, pk=pk, user=request.user
        )
        notification.delete()
        messages.success(request, 'Notification deleted.')

        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'success'})

    return redirect('notifications:notification_list')
