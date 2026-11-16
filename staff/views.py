import secrets
from django.shortcuts import render, redirect, get_object_or_404, reverse
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Q
from accounts.forms import UserRegistrationForm, UserUpdateForm
from accounts.models import UserProfile
from academics.models import Department
from .models import StaffProfile
from .forms import StaffProfileForm
from accounts.decorators import role_required


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def staff_list(request):
    staff = StaffProfile.objects.select_related('user', 'department').all()
    if request.user.role == 'HOD':
        dept = request.user.hod_departments.first()
        if dept:
            staff = staff.filter(department=dept)
    query = request.GET.get('search', '')
    if query:
        staff = staff.filter(
            Q(user__first_name__icontains=query)
            | Q(user__last_name__icontains=query)
            | Q(employee_id__icontains=query)
        )
    dept_filter = request.GET.get('department', '')
    if dept_filter:
        staff = staff.filter(department_id=dept_filter)
    role_filter = request.GET.get('role', '')
    if role_filter:
        staff = staff.filter(user__role=role_filter)
    status_filter = request.GET.get('status', '')
    if status_filter == 'active':
        staff = staff.filter(is_active=True)
    elif status_filter == 'inactive':
        staff = staff.filter(is_active=False)

    filtered_qs = staff
    paginator = Paginator(staff, 20)
    page = request.GET.get('page')
    staff = paginator.get_page(page)
    if request.user.role == 'HOD':
        dept = request.user.hod_departments.first()
        departments = Department.objects.filter(pk=dept.pk) if dept else Department.objects.none()
    else:
        departments = Department.objects.filter(is_active=True)
    context = {
        'staff_list': staff,
        'query': query,
        'departments': departments,
        'total_staff': filtered_qs.count(),
        'active_staff': filtered_qs.filter(is_active=True).count(),
        'placement_officers': filtered_qs.filter(user__role='PLACEMENT_OFFICER').count(),
        'departments_count': departments.count(),
    }
    return render(request, 'staff/staff_list.html', context)


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def staff_create(request):
    if request.method == 'POST':
        user_form = UserRegistrationForm(request.POST)
        staff_form = StaffProfileForm(request.POST)
        if user_form.is_valid() and staff_form.is_valid():
            user = user_form.save()
            if request.user.role == 'HOD':
                user.role = 'CLASS_ADVISOR'
            else:
                user.role = request.POST.get('role', 'CLASS_ADVISOR')
            user.save()
            UserProfile.objects.create(user=user)
            staff = staff_form.save(commit=False)
            staff.user = user
            if request.user.role == 'HOD':
                dept = request.user.hod_departments.first()
                if dept:
                    staff.department = dept
            staff.save()
            messages.success(request, 'Staff member created.')
            return redirect('staff:staff_list')
    else:
        user_form = UserRegistrationForm()
        staff_form = StaffProfileForm()
    departments = Department.objects.filter(is_active=True)
    hod_dept = None
    if request.user.role == 'HOD':
        hod_dept = request.user.hod_departments.first()
        if hod_dept:
            departments = Department.objects.filter(pk=hod_dept.pk)
    return render(request, 'staff/staff_create.html', {
        'user_form': user_form, 'staff_form': staff_form,
        'departments': departments, 'hod_dept': hod_dept,
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def staff_detail(request, pk):
    staff = get_object_or_404(StaffProfile.objects.select_related('user', 'department'), pk=pk)
    if request.user.role == 'HOD':
        hod_dept = request.user.hod_departments.first()
        if hod_dept and staff.department_id != hod_dept.pk:
            messages.error(request, 'You do not have permission to view this staff member.')
            return redirect('staff:staff_list')
    from academics.models import Section
    sections = Section.objects.filter(class_advisor=staff.user).select_related('year', 'year__course', 'year__course__department')
    for section in sections:
        section.student_count = section.current_count
    return render(request, 'staff/staff_detail.html', {'staff': staff, 'assigned_sections': sections})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def staff_update(request, pk):
    staff = get_object_or_404(StaffProfile, pk=pk)
    user = staff.user
    if request.user.role == 'HOD':
        hod_dept = request.user.hod_departments.first()
        if hod_dept and staff.department_id != hod_dept.pk:
            messages.error(request, 'You do not have permission to edit this staff member.')
            return redirect('staff:staff_list')
    if request.method == 'POST':
        user_form = UserUpdateForm(request.POST, request.FILES, instance=user)
        staff_form = StaffProfileForm(request.POST, instance=staff)
        if request.user.role == 'HOD' and hod_dept:
            staff_form.fields['department'].queryset = Department.objects.filter(pk=hod_dept.pk)
        else:
            staff_form.fields['department'].queryset = Department.objects.filter(is_active=True)
        if user_form.is_valid() and staff_form.is_valid():
            user_form.save()
            staff_form.save()
            messages.success(request, 'Staff updated.')
            return redirect('staff:staff_detail', pk=pk)
    else:
        user_form = UserUpdateForm(instance=user)
        staff_form = StaffProfileForm(instance=staff)
        if request.user.role == 'HOD':
            user_form.fields['role'].choices = [('CLASS_ADVISOR', 'Class Advisor')]
        if staff.department:
            staff_form.fields['department'].queryset = Department.objects.filter(pk=staff.department.pk)
        else:
            staff_form.fields['department'].queryset = Department.objects.filter(is_active=True)
    departments = Department.objects.filter(is_active=True)
    return render(request, 'staff/staff_update.html', {
        'user_form': user_form, 'staff_form': staff_form, 'staff': staff,
        'departments': departments,
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def staff_deactivate(request, pk):
    staff = get_object_or_404(StaffProfile, pk=pk)
    session_key = f"staff_deactivate_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('staff:staff_deactivate', pk=pk)
        request.session.pop(session_key, None)
        staff.user.is_active = False
        staff.user.save(update_fields=['is_active'])
        staff.is_active = False
        staff.save(update_fields=['is_active'])
        messages.success(request, f'{staff.user.get_full_name()} has been deactivated.')
        return redirect('staff:staff_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'staff/staff_confirm_deactivate.html', {
        'staff': staff,
        'confirm_code': code,
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def staff_delete(request, pk):
    staff = get_object_or_404(StaffProfile, pk=pk)
    if request.user.role == 'HOD' and staff.user.role != 'CLASS_ADVISOR':
        messages.error(request, 'You can only delete Class Advisor accounts.')
        return redirect('staff:staff_list')
    if request.method == 'POST':
        confirm_code = request.POST.get('confirm_code', '').strip()
        stored_code = request.session.get('staff_delete_code')
        if confirm_code != stored_code:
            messages.error(request, 'Incorrect confirmation code. Please try again.')
            return redirect('staff:staff_delete', pk=pk)
        request.session.pop('staff_delete_code', None)
        name = staff.user.get_full_name()
        user = staff.user
        staff.delete()
        user.delete()
        messages.success(request, f'{name} has been deleted permanently.')
        return redirect('staff:staff_list')
    import secrets
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session['staff_delete_code'] = code
    return render(request, 'staff/staff_confirm_delete.html', {'staff': staff, 'confirm_code': code})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def staff_delete_all(request):
    from academics.models import Department
    dept_filter = request.GET.get('department', '')
    staff_qs = StaffProfile.objects.select_related('user', 'department')
    if dept_filter:
        staff_qs = staff_qs.filter(department_id=dept_filter)
    staff_qs = staff_qs.filter(user__is_active=True)
    count = staff_qs.count()
    departments = Department.objects.filter(is_active=True)

    session_key = "staff_delete_all_code"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            url = reverse('staff:staff_delete_all')
            if dept_filter:
                url += f'?department={dept_filter}'
            return redirect(url)
        request.session.pop(session_key, None)
        for sp in staff_qs:
            sp.user.is_active = False
            sp.user.save(update_fields=['is_active'])
            sp.is_active = False
            sp.save(update_fields=['is_active'])
        dept_name = departments.filter(pk=dept_filter).first().name if dept_filter else 'All'
        messages.success(request, f'All {count} staff in {dept_name} have been deactivated.')
        return redirect('staff:staff_list')

    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'staff/staff_delete_all.html', {
        'count': count, 'departments': departments, 'dept_filter': dept_filter,
        'confirm_code': code,
    })
