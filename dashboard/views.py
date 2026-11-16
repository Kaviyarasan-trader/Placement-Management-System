from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.utils import timezone
from accounts.decorators import role_required
from students.models import Student
from placements.models import PlacementDrive, PlacementResult, PlacementRegistration
from companies.models import Company
from alumni.models import AlumniProfile
from notifications.models import Notification


@login_required
def main_dashboard(request):
    role = request.user.role
    if role == 'SUPER_ADMIN':
        return super_admin_dashboard(request)
    elif role == 'PRINCIPAL':
        return principal_dashboard(request)
    elif role == 'PLACEMENT_OFFICER':
        return placement_officer_dashboard(request)
    elif role == 'HOD':
        return hod_dashboard(request)
    elif role == 'CLASS_ADVISOR':
        return class_advisor_dashboard(request)
    elif role == 'STUDENT':
        return student_dashboard(request)
    elif role == 'COMPANY_HR':
        return company_hr_dashboard(request)
    elif role == 'ALUMNI':
        return alumni_dashboard(request)
    return render(request, 'dashboard/super_admin_dashboard.html')


@login_required
@role_required('SUPER_ADMIN')
def super_admin_dashboard(request):
    total_students = Student.objects.filter(is_active=True, is_deleted=False).count()
    total_placed = PlacementResult.objects.filter(result='SELECTED').values('student').distinct().count()
    total_companies = Company.objects.filter(is_active=True).count()
    active_drives = PlacementDrive.objects.filter(status__in=['REGISTRATION_OPEN', 'IN_PROGRESS']).count()
    total_alumni = AlumniProfile.objects.count()
    placement_rate = round((total_placed / total_students * 100), 1) if total_students else 0
    dept_wise = (
        Student.objects.filter(is_active=True, is_deleted=False)
        .values('department__name')
        .annotate(total=Count('id'))
        .order_by('department__name')
    )
    recent_results = PlacementResult.objects.select_related(
        'student', 'student__user', 'drive', 'drive__company'
    ).order_by('-created_at')[:10]
    upcoming_drives = PlacementDrive.objects.filter(
        status__in=['REGISTRATION_OPEN', 'DRAFT']
    ).select_related('company').order_by('drive_date')[:5]
    notifications = Notification.objects.filter(user=request.user, is_read=False)[:5]
    context = {
        'total_students': total_students,
        'total_placed': total_placed,
        'total_companies': total_companies,
        'active_drives': active_drives,
        'total_alumni': total_alumni,
        'placement_rate': placement_rate,
        'dept_wise': dept_wise,
        'recent_results': recent_results,
        'upcoming_drives': upcoming_drives,
        'notifications': notifications,
    }
    return render(request, 'dashboard/super_admin_dashboard.html', context)


@login_required
@role_required('PRINCIPAL')
def principal_dashboard(request):
    total_students = Student.objects.filter(is_active=True, is_deleted=False).count()
    total_placed = PlacementResult.objects.filter(result='SELECTED').values('student').distinct().count()
    total_companies = Company.objects.filter(is_active=True).count()
    placement_rate = round((total_placed / total_students * 100), 1) if total_students else 0
    dept_wise = (
        Student.objects.filter(is_active=True, is_deleted=False)
        .values('department__name')
        .annotate(total=Count('id'))
        .order_by('department__name')
    )
    recent_results = PlacementResult.objects.select_related(
        'student', 'student__user', 'drive', 'drive__company'
    ).order_by('-created_at')[:10]
    context = {
        'total_students': total_students,
        'total_placed': total_placed,
        'total_companies': total_companies,
        'placement_rate': placement_rate,
        'dept_wise': dept_wise,
        'recent_results': recent_results,
    }
    return render(request, 'dashboard/principal_dashboard.html', context)


@login_required
@role_required('PLACEMENT_OFFICER')
def placement_officer_dashboard(request):
    total_students = Student.objects.filter(is_active=True, is_deleted=False).count()
    active_drives = PlacementDrive.objects.filter(
        status__in=['REGISTRATION_OPEN', 'IN_PROGRESS']
    ).select_related('company')
    pending_reg = PlacementRegistration.objects.filter(status='REGISTERED').count()
    upcoming_drives = PlacementDrive.objects.filter(
        status__in=['DRAFT', 'REGISTRATION_OPEN']
    ).select_related('company').order_by('drive_date')[:5]
    recent_results = PlacementResult.objects.select_related(
        'student', 'student__user', 'drive', 'drive__company'
    ).order_by('-created_at')[:10]
    total_companies = Company.objects.filter(is_active=True).count()
    total_placed = PlacementResult.objects.filter(result='SELECTED').values('student').distinct().count()
    context = {
        'total_students': total_students,
        'active_drives': active_drives,
        'active_drive_count': active_drives.count(),
        'pending_reg': pending_reg,
        'upcoming_drives': upcoming_drives,
        'recent_results': recent_results,
        'total_companies': total_companies,
        'total_placed': total_placed,
    }
    return render(request, 'dashboard/placement_officer_dashboard.html', context)


@login_required
@role_required('HOD', 'SUPER_ADMIN')
def hod_dashboard(request):
    from academics.models import Department
    staff_profile = getattr(request.user, 'staff_profile', None)
    if staff_profile:
        department = staff_profile.department
    else:
        department = Department.objects.first()
    total_students = Student.objects.filter(department=department, is_active=True, is_deleted=False).count()
    total_placed = PlacementResult.objects.filter(
        result='SELECTED', student__department=department
    ).values('student').distinct().count()
    placement_rate = round((total_placed / total_students * 100), 1) if total_students else 0
    dept_students = Student.objects.filter(
        department=department, is_active=True, is_deleted=False
    ).select_related('user', 'year', 'section')[:50]
    context = {
        'department': department,
        'total_students': total_students,
        'total_placed': total_placed,
        'placement_rate': placement_rate,
        'dept_students': dept_students,
    }
    return render(request, 'dashboard/hod_dashboard.html', context)


@login_required
@role_required('CLASS_ADVISOR', 'SUPER_ADMIN')
def class_advisor_dashboard(request):
    from academics.models import Section
    staff_profile = getattr(request.user, 'staff_profile', None)
    section = None
    if staff_profile:
        section = Section.objects.filter(class_advisor=request.user).first()
    students = Student.objects.filter(section=section, is_active=True, is_deleted=False).select_related(
        'user', 'year'
    ) if section else Student.objects.none()
    total = students.count()
    placed = PlacementResult.objects.filter(
        result='SELECTED', student__in=students
    ).values('student').distinct().count()
    context = {
        'section': section,
        'students': students,
        'total_students': total,
        'placed': placed,
        'placement_rate': round((placed / total * 100), 1) if total else 0,
    }
    return render(request, 'dashboard/class_advisor_dashboard.html', context)


@login_required
@role_required('STUDENT')
def student_dashboard(request):
    student = getattr(request.user, 'student_profile', None)
    if not student:
        return render(request, 'dashboard/student_dashboard.html', {'student': None})
    my_results = PlacementResult.objects.filter(student=student).select_related('drive', 'drive__company')
    my_registrations = PlacementRegistration.objects.filter(student=student).select_related('drive', 'drive__company')
    active_drives = PlacementDrive.objects.filter(
        status__in=['REGISTRATION_OPEN', 'REGISTRATION_CLOSED']
    ).select_related('company')
    today = timezone.now().date()
    registered_drive_ids = set(PlacementRegistration.objects.filter(
        student=student, status='REGISTERED'
    ).values_list('drive_id', flat=True))
    for d in active_drives:
        d.is_registered = d.id in registered_drive_ids
        if d.registration_deadline:
            diff = (d.registration_deadline - today).days
            if diff < 0:
                d.deadline_status = 'expired'
            elif diff == 0:
                d.deadline_status = 'today'
            elif diff <= 3:
                d.deadline_status = 'urgent'
            elif diff <= 7:
                d.deadline_status = 'warning'
            else:
                d.deadline_status = 'safe'
        else:
            d.deadline_status = 'none'
        eligible = True
        reasons = []
        if d.min_10th_percentage and (not student.sslc_percentage or student.sslc_percentage < d.min_10th_percentage):
            eligible = False
            reasons.append(f"10th: {student.sslc_percentage or 0}% < {d.min_10th_percentage}%")
        if d.min_12th_percentage and (not student.hsc_percentage or student.hsc_percentage < d.min_12th_percentage):
            eligible = False
            reasons.append(f"12th: {student.hsc_percentage or 0}% < {d.min_12th_percentage}%")
        d.is_eligible = eligible
        d.eligibility_reasons = reasons
    notifications = Notification.objects.filter(user=request.user, is_read=False)[:5]
    context = {
        'student': student,
        'my_results': my_results,
        'my_registrations': my_registrations,
        'active_drives': active_drives,
        'notifications': notifications,
    }
    return render(request, 'dashboard/student_dashboard.html', context)


@login_required
@role_required('COMPANY_HR')
def company_hr_dashboard(request):
    from companies.models import CompanyHR
    hr = CompanyHR.objects.filter(user=request.user).first()
    if not hr:
        return render(request, 'dashboard/company_hr_dashboard.html', {'company': None})
    company = hr.company
    drives = PlacementDrive.objects.filter(company=company).order_by('-drive_date')
    total_applications = sum(d.applications.count() for d in drives)
    total_selected = PlacementResult.objects.filter(
        drive__company=company, result='SELECTED'
    ).count()
    context = {
        'company': company,
        'drives': drives,
        'total_applications': total_applications,
        'total_selected': total_selected,
    }
    return render(request, 'dashboard/company_hr_dashboard.html', context)


@login_required
@role_required('ALUMNI')
def alumni_dashboard(request):
    alumni = AlumniProfile.objects.filter(user=request.user).first()
    events = AlumniProfile.objects.none()
    if alumni:
        from alumni.models import AlumniEvent
        events = AlumniEvent.objects.all()[:5]
    context = {
        'alumni': alumni,
        'events': events,
    }
    return render(request, 'dashboard/alumni_dashboard.html', context)
