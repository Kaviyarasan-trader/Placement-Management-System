import secrets
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from django.views.decorators.http import require_POST
from academics.models import Department
from .models import User, UserProfile, UserActivityLog
from .forms import (
    UserLoginForm, UserRegistrationForm, UserUpdateForm,
    UserProfileForm, PasswordChangeCustomForm
)
from .decorators import role_required


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard:main')
    if request.method == 'POST':
        form = UserLoginForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            ip = request.META.get('REMOTE_ADDR', '')
            UserActivityLog.objects.create(user=user, action='Login', ip_address=ip)
            messages.success(request, f'Welcome back, {user.get_full_name()}!')
            return redirect('dashboard:main')
        else:
            messages.error(request, 'Invalid email or password.')
    else:
        form = UserLoginForm()
    return render(request, 'login.html', {'form': form})


@login_required
@require_POST
def logout_view(request):
    ip = request.META.get('REMOTE_ADDR', '')
    UserActivityLog.objects.create(user=request.user, action='Logout', ip_address=ip)
    logout(request)
    messages.info(request, 'You have been logged out.')
    return redirect('accounts:login')


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def register_view(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.create(user=user)
            messages.success(request, f'User {user.get_full_name()} created successfully.')
            return redirect('accounts:user_list')
    else:
        form = UserRegistrationForm()
    departments = Department.objects.filter(is_active=True)
    return render(request, 'accounts/user_form.html', {
        'form': form, 'title': 'Create User', 'view_user': None, 'departments': departments,
    })


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    return render(request, 'accounts/profile.html', {'profile': profile})


@login_required
def edit_profile_view(request):
    user = request.user
    profile, _ = UserProfile.objects.get_or_create(user=user)
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, request.FILES, instance=user)
        profile_form = UserProfileForm(request.POST, instance=profile)
        if user_form.is_valid() and profile_form.is_valid():
            user_form.save()
            profile_form.save()
            messages.success(request, 'Profile updated successfully.')
            return redirect('accounts:profile')
    else:
        user_form = UserUpdateForm(instance=user)
        profile_form = UserProfileForm(instance=profile)
    return render(request, 'accounts/edit_profile.html', {
        'user_form': user_form, 'profile_form': profile_form
    })


@login_required
def change_password_view(request):
    if request.method == 'POST':
        form = PasswordChangeCustomForm(request.user, request.POST)
        if form.is_valid():
            form.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, 'Password changed successfully.')
            return redirect('accounts:profile')
    else:
        form = PasswordChangeCustomForm(request.user)
    return render(request, 'accounts/change_password.html', {'form': form})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def user_list_view(request):
    from students.models import Student
    from staff.models import StaffProfile
    from academics.models import Department, Section

    users = User.objects.all()
    query = request.GET.get('q', request.GET.get('search', ''))
    role_filter = request.GET.get('role', '')
    dept_filter = request.GET.get('department', '')
    section_filter = request.GET.get('section', '')
    status_filter = request.GET.get('status', '')

    if query:
        users = users.filter(
            Q(email__icontains=query)
            | Q(first_name__icontains=query)
            | Q(last_name__icontains=query)
        )
    if role_filter:
        users = users.filter(role=role_filter)
    if status_filter == 'active':
        users = users.filter(is_active=True)
    elif status_filter == 'inactive':
        users = users.filter(is_active=False)

    if dept_filter:
        student_user_ids = Student.objects.filter(department_id=dept_filter).values_list('user_id', flat=True)
        staff_user_ids = StaffProfile.objects.filter(department_id=dept_filter).values_list('user_id', flat=True)
        users = users.filter(Q(pk__in=student_user_ids) | Q(pk__in=staff_user_ids))

    if section_filter:
        student_user_ids = Student.objects.filter(section_id=section_filter).values_list('user_id', flat=True)
        users = users.filter(pk__in=student_user_ids)

    dept_map = {}
    section_map = {}
    student_qs = Student.objects.filter(user__in=users).select_related('department', 'section')
    for s in student_qs:
        dept_map[s.user_id] = s.department.name if s.department else ''
        section_map[s.user_id] = s.section.name if s.section else ''

    staff_qs = StaffProfile.objects.filter(user__in=users).select_related('department')
    for sp in staff_qs:
        if sp.user_id not in dept_map:
            dept_map[sp.user_id] = sp.department.name if sp.department else ''
        section_map.setdefault(sp.user_id, '')

    total_users = User.objects.count()
    active_users = User.objects.filter(is_active=True).count()
    student_count = User.objects.filter(role='STUDENT').count()
    staff_count = User.objects.filter(role__in=['HOD', 'CLASS_ADVISOR', 'PLACEMENT_OFFICER']).count()
    admin_count = User.objects.filter(role__in=['SUPER_ADMIN', 'PRINCIPAL']).count()
    inactive_count = User.objects.filter(is_active=False).count()

    departments = Department.objects.filter(is_active=True)
    sections = Section.objects.filter(is_active=True)
    paginator = Paginator(users, 20)
    page = request.GET.get('page')
    users_page = paginator.get_page(page)
    for u in users_page:
        u.dept_name = dept_map.get(u.id, '')
        u.section_name = section_map.get(u.id, '')
    return render(request, 'accounts/user_list.html', {
        'users': users_page, 'query': query, 'role_filter': role_filter,
        'dept_filter': dept_filter, 'section_filter': section_filter,
        'departments': departments, 'sections': sections,
        'dept_map': dept_map, 'section_map': section_map,
        'total_users': total_users, 'active_users': active_users,
        'student_count': student_count, 'staff_count': staff_count,
        'admin_count': admin_count, 'inactive_count': inactive_count,
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def user_detail_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    profile, _ = UserProfile.objects.get_or_create(user=user_obj)
    return render(request, 'accounts/user_detail.html', {'view_user': user_obj, 'profile': profile})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def user_update_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    if request.method == 'POST':
        form = UserUpdateForm(request.POST, request.FILES, instance=user_obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'User updated successfully.')
            return redirect('accounts:user_detail', pk=pk)
    else:
        form = UserUpdateForm(instance=user_obj)
    departments = Department.objects.filter(is_active=True)
    return render(request, 'accounts/user_form.html', {
        'form': form, 'title': 'Edit User', 'view_user': user_obj, 'departments': departments,
    })


@login_required
@role_required('SUPER_ADMIN')
def deactivate_user_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    session_key = f"deactivate_user_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('accounts:deactivate_user', pk=pk)
        request.session.pop(session_key, None)
        user_obj.is_active = False
        user_obj.save(update_fields=['is_active'])
        messages.success(request, f'{user_obj.get_full_name()} has been deactivated.')
        return redirect('accounts:user_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'accounts/user_confirm_deactivate.html', {
        'user_obj': user_obj,
        'confirm_code': code,
    })


@login_required
@role_required('SUPER_ADMIN')
def activate_user_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    user_obj.is_active = True
    user_obj.save(update_fields=['is_active'])
    messages.success(request, f'{user_obj.get_full_name()} has been activated.')
    return redirect('accounts:user_list')


@login_required
@role_required('SUPER_ADMIN')
def delete_user_view(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    session_key = f"delete_user_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('accounts:delete_user', pk=pk)
        request.session.pop(session_key, None)
        name = user_obj.get_full_name()
        user_obj.delete()
        messages.success(request, f'{name} has been permanently deleted.')
        return redirect('accounts:user_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'accounts/user_confirm_delete.html', {
        'user_obj': user_obj,
        'confirm_code': code,
    })
