import secrets
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from .models import PlacementDrive, PlacementRegistration, EligibleStudent, PlacementResult
from .forms import PlacementDriveForm, PlacementResultForm
from accounts.decorators import role_required
from collections import OrderedDict


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER', 'PRINCIPAL')
def drive_list(request):
    drives = PlacementDrive.objects.select_related('company', 'academic_year').all()
    status_filter = request.GET.get('status', '')
    if status_filter:
        drives = drives.filter(status=status_filter)
    total_drives_qs = PlacementDrive.objects.all()
    paginator = Paginator(drives, 20)
    page = request.GET.get('page')
    drives = paginator.get_page(page)
    total_drives = total_drives_qs.count()
    upcoming_drives = total_drives_qs.filter(status__in=['DRAFT', 'REGISTRATION_OPEN', 'REGISTRATION_CLOSED']).count()
    completed_drives = total_drives_qs.filter(status='COMPLETED').count()
    total_selected = PlacementResult.objects.filter(result='SELECTED').count()
    return render(request, 'placements/drive_list.html', {
        'drives': drives, 'status_filter': status_filter,
        'status_choices': PlacementDrive.STATUS_CHOICES,
        'total_drives': total_drives,
        'upcoming_drives': upcoming_drives,
        'completed_drives': completed_drives,
        'total_selected': total_selected,
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def drive_create(request):
    if request.method == 'POST':
        form = PlacementDriveForm(request.POST)
        if form.is_valid():
            drive = form.save(commit=False)
            drive.created_by = request.user
            drive.save()
            drive.departments.set(request.POST.getlist('departments'))
            messages.success(request, 'Placement drive created.')
            return redirect('placements:drive_detail', pk=drive.pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PlacementDriveForm()
    from companies.models import Company
    from academics.models import AcademicYear, Department
    companies = Company.objects.filter(is_deleted=False, is_active=True)
    academic_years = AcademicYear.objects.all()
    departments = Department.objects.filter(is_active=True)
    return render(request, 'placements/drive_create.html', {
        'form': form, 'companies': companies, 'academic_years': academic_years,
        'departments': departments, 'selected_departments': [],
    })


@login_required
def drive_detail(request, pk):
    drive = get_object_or_404(PlacementDrive.objects.select_related('company'), pk=pk)
    from academics.models import Department
    registrations = drive.registrations.select_related('student', 'student__user', 'student__department', 'student__section').filter(status='REGISTERED')
    eligible = drive.eligible_students.select_related('student', 'student__user').all()
    applications = drive.applications.select_related('student', 'student__user').all()
    results = drive.results.select_related('student', 'student__user').all()
    already_registered = False
    is_eligible = True
    eligibility_reasons = []
    from datetime import date
    registration_closed = drive.status != 'REGISTRATION_OPEN' or (drive.registration_deadline and drive.registration_deadline < date.today())
    student = getattr(request.user, 'student_profile', None)
    if student:
        already_registered = PlacementRegistration.objects.filter(drive=drive, student=student, status='REGISTERED').exists()
        if drive.min_10th_percentage and (not student.sslc_percentage or student.sslc_percentage < drive.min_10th_percentage):
            is_eligible = False
            eligibility_reasons.append(f"10th: {student.sslc_percentage or 0}% is below minimum {drive.min_10th_percentage}%")
        if drive.min_12th_percentage and (not student.hsc_percentage or student.hsc_percentage < drive.min_12th_percentage):
            is_eligible = False
            eligibility_reasons.append(f"12th: {student.hsc_percentage or 0}% is below minimum {drive.min_12th_percentage}%")
    eligible_students = drive.eligible_students.filter(is_eligible=True).select_related('student', 'student__user', 'student__department', 'student__section')
    ineligible_students = drive.eligible_students.filter(is_eligible=False).select_related('student', 'student__user', 'student__department', 'student__section')
    eligible_dept_section = OrderedDict()
    for es in eligible_students:
        dept_name = es.student.department.name if es.student.department else 'Unknown'
        sec_name = es.student.section.name if es.student.section else 'N/A'
        key = f"{dept_name} - {sec_name}"
        eligible_dept_section.setdefault(key, []).append(es)
    ineligible_dept_section = OrderedDict()
    for es in ineligible_students:
        dept_name = es.student.department.name if es.student.department else 'Unknown'
        sec_name = es.student.section.name if es.student.section else 'N/A'
        key = f"{dept_name} - {sec_name}"
        ineligible_dept_section.setdefault(key, []).append(es)
    registered_dept_section = OrderedDict()
    for reg in registrations:
        dept_name = reg.student.department.name if reg.student.department else 'Unknown'
        sec_name = reg.student.section.name if reg.student.section else 'N/A'
        key = f"{dept_name} - {sec_name}"
        registered_dept_section.setdefault(key, []).append(reg)
    existing_results = {r.student_id: r for r in results}
    results_dept_section = OrderedDict()
    for reg in registrations:
        dept_name = reg.student.department.name if reg.student.department else 'Unknown'
        sec_name = reg.student.section.name if reg.student.section else 'N/A'
        key = f"{dept_name} - {sec_name}"
        result_obj = existing_results.get(reg.student_id)
        results_dept_section.setdefault(key, []).append({'eligible_student': None, 'result': result_obj, 'registration': reg})
    return render(request, 'placements/drive_detail.html', {
        'drive': drive, 'registrations': registrations, 'eligible': eligible,
        'applications': applications, 'results': results,
        'already_registered': already_registered,
        'is_eligible': is_eligible,
        'eligibility_reasons': eligibility_reasons,
        'eligible_dept_section': eligible_dept_section,
        'ineligible_dept_section': ineligible_dept_section,
        'registered_dept_section': registered_dept_section,
        'results_dept_section': results_dept_section,
        'registration_closed': registration_closed,
        'eligible_count': eligible_students.count(),
        'ineligible_count': ineligible_students.count(),
        'result_selected_count': results.filter(result='SELECTED').count(),
        'result_rejected_count': results.filter(result='REJECTED').count(),
        'result_onhold_count': results.filter(result='ON_HOLD').count(),
        'result_pending_count': results.filter(result='PENDING').count(),
        'departments': Department.objects.filter(
            students__placement_registrations__drive=drive, students__placement_registrations__status='REGISTERED'
        ).distinct(),
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def drive_update(request, pk):
    drive = get_object_or_404(PlacementDrive, pk=pk)
    if request.method == 'POST':
        form = PlacementDriveForm(request.POST, instance=drive)
        if form.is_valid():
            drive = form.save(commit=False)
            drive.save()
            drive.departments.set(request.POST.getlist('departments'))
            messages.success(request, 'Drive updated.')
            return redirect('placements:drive_detail', pk=pk)
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        form = PlacementDriveForm(instance=drive)
    from companies.models import Company
    from academics.models import AcademicYear, Department
    companies = Company.objects.filter(is_deleted=False, is_active=True)
    departments = Department.objects.filter(is_active=True)
    academic_years = AcademicYear.objects.all()
    selected_departments = list(drive.departments.values_list('id', flat=True))
    return render(request, 'placements/drive_create.html', {
        'form': form, 'drive': drive, 'companies': companies,
        'departments': departments, 'selected_departments': selected_departments,
        'academic_years': academic_years,
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def drive_delete(request, pk):
    drive = get_object_or_404(PlacementDrive, pk=pk)
    session_key = f"drive_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('placements:drive_delete', pk=pk)
        request.session.pop(session_key, None)
        drive.delete()
        messages.success(request, 'Drive deleted.')
        return redirect('placements:drive_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'common/confirm_delete.html', {
        'object_name': drive.title,
        'object_details': {'Title': drive.title, 'Company': drive.company.name if drive.company else '-', 'Date': drive.drive_date.strftime('%d %b %Y') if drive.drive_date else '-'},
        'confirm_code': code,
        'cancel_url': '/placements/',
    })


@login_required
def drive_register(request, pk):
    drive = get_object_or_404(PlacementDrive, pk=pk)
    student = getattr(request.user, 'student_profile', None)
    if not student:
        messages.error(request, 'Only students can register for drives.')
        return redirect('placements:drive_list')
    if drive.status != 'REGISTRATION_OPEN':
        messages.error(request, 'Registration is not open for this drive.')
        return redirect('placements:my_placements')
    if PlacementRegistration.objects.filter(drive=drive, student=student, status='REGISTERED').exists():
        messages.warning(request, 'You are already registered for this drive.')
        return redirect('placements:drive_detail', pk=pk)
    existing = PlacementRegistration.objects.filter(drive=drive, student=student).first()
    if existing:
        existing.status = 'REGISTERED'
        existing.cancellation_reason = ''
        existing.save()
    else:
        PlacementRegistration.objects.create(drive=drive, student=student)
    PlacementResult.objects.get_or_create(drive=drive, student=student, defaults={'result': 'PENDING'})
    messages.success(request, f'Successfully registered for {drive.title}.')
    return redirect('placements:my_placements')


@login_required
def drive_cancel_registration(request, pk):
    drive = get_object_or_404(PlacementDrive, pk=pk)
    student = getattr(request.user, 'student_profile', None)
    if student:
        reg = PlacementRegistration.objects.filter(drive=drive, student=student).first()
        if reg and reg.status == 'REGISTERED':
            reg.status = 'CANCELLED'
            reg.cancellation_reason = 'Cancelled by student'
            reg.save()
            PlacementResult.objects.filter(drive=drive, student=student).delete()
            messages.info(request, 'Registration cancelled.')
        else:
            messages.info(request, 'You were not registered for this drive.')
    if getattr(request.user, 'student_profile', None):
        return redirect('placements:my_placements')
    return redirect('placements:drive_detail', pk=pk)


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def generate_eligible_students(request, pk):
    drive = get_object_or_404(PlacementDrive, pk=pk)
    from students.models import Student
    from academics.models import PlacementConfig
    config = PlacementConfig.objects.filter(is_active=True).first()
    eligible_years = [int(y.strip()) for y in drive.eligible_years.split(',') if y.strip().isdigit()]
    students = Student.objects.filter(
        is_active=True, is_deleted=False, is_placement_eligible=True,
        year__year_number__in=eligible_years
    )
    if drive.departments.exists():
        eligible_dept_ids = drive.departments.values_list('id', flat=True)
        students = students.filter(department_id__in=eligible_dept_ids)

    count = 0
    for student in students:
        notes = []
        is_eligible = True
        if hasattr(student, 'semester_marks'):
            latest_marks = student.semester_marks.order_by('-semester__semester_number').first()
            if latest_marks and hasattr(latest_marks, 'cgpa') and latest_marks.cgpa and config:
                min_cgpa = config.min_cgpa
                if latest_marks.cgpa < min_cgpa:
                    is_eligible = False
                    notes.append(f'CGPA {latest_marks.cgpa} below min {min_cgpa}')
        arrear = student.arrear_histories.order_by('-semester__semester_number').first()
        if arrear and config:
            if arrear.standing_arrears > config.max_standing_arrears:
                is_eligible = False
                notes.append(f'Standing arrears {arrear.standing_arrears} exceeds max {config.max_standing_arrears}')
        if drive.min_10th_percentage and (not student.sslc_percentage or student.sslc_percentage < drive.min_10th_percentage):
            is_eligible = False
            notes.append(f'10th percentage {student.sslc_percentage or 0} below min {drive.min_10th_percentage}')
        if drive.min_12th_percentage and (not student.hsc_percentage or student.hsc_percentage < drive.min_12th_percentage):
            is_eligible = False
            notes.append(f'12th percentage {student.hsc_percentage or 0} below min {drive.min_12th_percentage}')

        EligibleStudent.objects.update_or_create(
            drive=drive, student=student,
            defaults={
                'is_eligible': is_eligible,
                'eligibility_notes': '; '.join(notes),
                'auto_generated': True,
            }
        )
        if is_eligible:
            count += 1

    messages.success(request, f'Eligibility check complete. {count} students eligible.')
    return redirect('placements:drive_detail', pk=pk)


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def result_list(request, pk):
    drive = get_object_or_404(PlacementDrive, pk=pk)
    results = drive.results.select_related('student', 'student__user', 'student__department').all()
    counts = {'SELECTED': 0, 'REJECTED': 0, 'PENDING': 0, 'ON_HOLD': 0}
    for r in results:
        counts[r.result] = counts.get(r.result, 0) + 1
    return render(request, 'placements/result_list.html', {
        'drive': drive,
        'results': results,
        'total_results': results.count(),
        'selected_count': counts['SELECTED'],
        'rejected_count': counts['REJECTED'],
        'pending_count': counts['PENDING'] + counts['ON_HOLD'],
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def result_create(request, drive_pk):
    drive = get_object_or_404(PlacementDrive, pk=drive_pk)
    instance = None
    result_id = request.GET.get('result_id') or request.POST.get('result_id')
    if result_id:
        instance = get_object_or_404(PlacementResult, pk=result_id, drive=drive)
    if request.method == 'POST':
        form = PlacementResultForm(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            form.save()
            messages.success(request, 'Result added.' if instance is None else 'Result updated.')
            return redirect('placements:result_list', pk=drive_pk)
    else:
        form = PlacementResultForm(instance=instance, initial={} if instance else {'drive': drive})
    return render(request, 'placements/result_form.html', {'form': form, 'drive': drive, 'result': instance})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def result_update_inline(request, pk):
    result = get_object_or_404(PlacementResult, pk=pk)
    if request.method == 'POST':
        new_result = request.POST.get('result', 'PENDING')
        if new_result in dict(PlacementResult.RESULT_CHOICES):
            result.result = new_result
            result.save()
            messages.success(request, f'{result.student} marked as {new_result}.')
    return redirect('placements:drive_detail', pk=result.drive.pk)


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def result_create_inline(request, drive_pk):
    drive = get_object_or_404(PlacementDrive, pk=drive_pk)
    if request.method == 'POST':
        student_id = request.POST.get('student_id')
        new_result = request.POST.get('result', 'PENDING')
        from students.models import Student
        student = get_object_or_404(Student, pk=student_id)
        PlacementResult.objects.update_or_create(
            drive=drive, student=student,
            defaults={'result': new_result},
        )
        messages.success(request, f'{student} marked as {new_result}.')
    return redirect('placements:drive_detail', pk=drive_pk)


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def bulk_result_update(request, drive_pk):
    drive = get_object_or_404(PlacementDrive, pk=drive_pk)
    if request.method == 'POST':
        new_result = request.POST.get('result', 'PENDING')
        student_ids = request.POST.getlist('student_ids')
        if new_result in dict(PlacementResult.RESULT_CHOICES) and student_ids:
            from students.models import Student
            count = 0
            for sid in student_ids:
                student = Student.objects.filter(pk=sid).first()
                if student:
                    PlacementResult.objects.update_or_create(
                        drive=drive, student=student,
                        defaults={'result': new_result},
                    )
                    count += 1
            messages.success(request, f'{count} student(s) marked as {new_result}.')
    return redirect('placements:drive_detail', pk=drive_pk)


@login_required
def my_placements(request):
    student = getattr(request.user, 'student_profile', None)
    if not student:
        return redirect('dashboard:main')
    results = PlacementResult.objects.filter(student=student).select_related('drive', 'drive__company')
    registrations = PlacementRegistration.objects.filter(student=student).select_related('drive', 'drive__company', 'student', 'student__user')
    total_registrations = registrations.count()
    selected_count = results.filter(result='SELECTED').count()
    rejected_count = results.filter(result='REJECTED').count()
    onhold_count = results.filter(result='ON_HOLD').count()
    pending_count = results.filter(result='PENDING').count()
    upcoming_drives = PlacementDrive.objects.filter(status__in=['REGISTRATION_OPEN', 'DRAFT']).count()
    results_by_drive = {r.drive_id: r for r in results}
    return render(request, 'placements/my_placements.html', {
        'results': results, 'registrations': registrations,
        'results_by_drive': results_by_drive,
        'total_registrations': total_registrations,
        'selected_count': selected_count,
        'rejected_count': rejected_count,
        'onhold_count': onhold_count,
        'pending_count': pending_count,
        'upcoming_count': upcoming_drives,
    })
