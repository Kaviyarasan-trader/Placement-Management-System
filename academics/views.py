import secrets
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Count, Q
from django.http import JsonResponse
from .models import AcademicYear, Department, Course, Year, Section, Semester, PlacementConfig
from .forms import (
    AcademicYearForm, DepartmentForm, CourseForm, YearForm,
    SectionForm, SemesterForm, PlacementConfigForm
)
from accounts.decorators import role_required


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def academic_year_list(request):
    years = AcademicYear.objects.all()
    return render(request, 'academics/academic_year_list.html', {'years': years})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def academic_year_create(request):
    if request.method == 'POST':
        form = AcademicYearForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Academic year created.')
            return redirect('academics:academic_year_list')
    else:
        form = AcademicYearForm()
    return render(request, 'academics/academic_year_form.html', {'form': form, 'title': 'Add Academic Year'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def academic_year_update(request, pk):
    obj = get_object_or_404(AcademicYear, pk=pk)
    if request.method == 'POST':
        form = AcademicYearForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Academic year updated.')
            return redirect('academics:academic_year_list')
    else:
        form = AcademicYearForm(instance=obj)
    return render(request, 'academics/academic_year_form.html', {'form': form, 'title': 'Edit Academic Year'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def academic_year_delete(request, pk):
    obj = get_object_or_404(AcademicYear, pk=pk)
    session_key = f"acad_year_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('academics:academic_year_delete', pk=pk)
        request.session.pop(session_key, None)
        obj.delete()
        messages.success(request, 'Academic year deleted.')
        return redirect('academics:academic_year_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'common/confirm_delete.html', {
        'object_name': str(obj),
        'object_details': {'Name': str(obj)},
        'confirm_code': code,
        'cancel_url': reverse('academics:academic_year_list'),
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def department_list(request):
    User = get_user_model()
    from students.models import Student
    departments = Department.objects.all()
    if request.user.role == 'HOD':
        dept = request.user.hod_departments.first()
        if dept:
            departments = departments.filter(pk=dept.pk)
    total_courses = Course.objects.filter(department__in=departments, is_active=True).count()
    total_students = Student.objects.filter(department__in=departments, user__is_active=True).count()
    total_faculty = User.objects.filter(is_active=True, role='CLASS_ADVISOR', staff_profile__department__in=departments).count()

    for dept_obj in departments:
        dept_obj.course_count = Course.objects.filter(department=dept_obj, is_active=True).count()
        dept_obj.student_count = Student.objects.filter(department=dept_obj, user__is_active=True).count()
        dept_obj.faculty_count = User.objects.filter(is_active=True, role='CLASS_ADVISOR', staff_profile__department=dept_obj).count()

    return render(request, 'academics/department_list.html', {
        'departments': departments,
        'total_courses': total_courses,
        'total_students': total_students,
        'total_faculty': total_faculty,
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def department_create(request):
    if request.method == 'POST':
        form = DepartmentForm(request.POST)
        if form.is_valid():
            department = form.save()
            hod_user = form.cleaned_data.get('hod')
            hod_email = form.cleaned_data.get('hod_email')
            if not hod_user and hod_email:
                from django.contrib.auth import get_user_model
                User = get_user_model()
                hod_user = User.objects.create_user(
                    email=hod_email,
                    password=form.cleaned_data['hod_password'],
                    first_name=form.cleaned_data.get('hod_first_name', ''),
                    last_name=form.cleaned_data.get('hod_last_name', ''),
                    role='HOD',
                )
                department.hod = hod_user
                department.save()
            messages.success(request, 'Department created.')
            return redirect('academics:department_list')
    else:
        form = DepartmentForm()
    return render(request, 'academics/department_form.html', {'form': form, 'department': None, 'title': 'Add Department'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def department_update(request, pk):
    obj = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        form = DepartmentForm(request.POST, instance=obj)
        if form.is_valid():
            department = form.save()
            hod_user = department.hod
            hod_email = form.cleaned_data.get('hod_email')
            if hod_user and hod_email:
                hod_user.first_name = form.cleaned_data.get('hod_first_name', hod_user.first_name)
                hod_user.last_name = form.cleaned_data.get('hod_last_name', hod_user.last_name)
                hod_user.email = hod_email
                new_password = form.cleaned_data.get('hod_password')
                if new_password:
                    hod_user.set_password(new_password)
                hod_user.save()
            elif not hod_user and hod_email:
                from django.contrib.auth import get_user_model
                User = get_user_model()
                hod_user = User.objects.create_user(
                    email=hod_email,
                    password=form.cleaned_data['hod_password'],
                    first_name=form.cleaned_data.get('hod_first_name', ''),
                    last_name=form.cleaned_data.get('hod_last_name', ''),
                    role='HOD',
                )
                department.hod = hod_user
                department.save()
            messages.success(request, 'Department updated.')
            return redirect('academics:department_list')
    else:
        form = DepartmentForm(instance=obj)
    return render(request, 'academics/department_form.html', {'form': form, 'department': obj, 'title': 'Edit Department'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def department_delete(request, pk):
    obj = get_object_or_404(Department, pk=pk)
    session_key = f"dept_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('academics:department_delete', pk=pk)
        request.session.pop(session_key, None)
        hod = obj.hod
        obj.delete()
        if hod:
            hod.delete()
        messages.success(request, 'Department deleted.')
        return redirect('academics:department_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'common/confirm_delete.html', {
        'object_name': str(obj),
        'object_details': {'Name': obj.name, 'Code': obj.code},
        'confirm_code': code,
        'cancel_url': reverse('academics:department_list'),
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def course_list(request):
    courses = Course.objects.select_related('department').all()
    selected_dept = request.GET.get('department', '')
    if request.user.role == 'HOD':
        hod_dept = request.user.hod_departments.first()
        if hod_dept:
            courses = courses.filter(department=hod_dept)
            selected_dept = str(hod_dept.pk)
    else:
        if selected_dept:
            courses = courses.filter(department_id=selected_dept)
    return render(request, 'academics/course_list.html', {
        'courses': courses, 'departments': Department.objects.all(), 'selected_dept': selected_dept
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def course_create(request):
    if request.method == 'POST':
        form = CourseForm(request.POST)
        if form.is_valid():
            course = form.save()
            messages.success(request, 'Course created.')
            dept_id = request.POST.get('department') or request.GET.get('department')
            if dept_id:
                return redirect(f"{reverse('academics:course_list')}?department={dept_id}")
            return redirect('academics:course_list')
    else:
        form = CourseForm()
        dept_id = request.GET.get('department')
        if dept_id:
            try:
                dept = Department.objects.get(pk=int(dept_id))
                form.fields['department'].queryset = Department.objects.filter(pk=dept.pk)
                form.fields['department'].initial = dept
            except (Department.DoesNotExist, ValueError, TypeError):
                form.fields['department'].queryset = Department.objects.filter(is_active=True).order_by('name')
        else:
            form.fields['department'].queryset = Department.objects.filter(is_active=True).order_by('name')
    return render(request, 'academics/course_form.html', {'form': form, 'course': None, 'title': 'Add Course'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def course_update(request, pk):
    obj = get_object_or_404(Course, pk=pk)
    if request.method == 'POST':
        form = CourseForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Course updated.')
            return redirect('academics:course_list')
    else:
        form = CourseForm(instance=obj)
    return render(request, 'academics/course_form.html', {'form': form, 'course': obj, 'title': 'Edit Course'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def course_delete(request, pk):
    obj = get_object_or_404(Course, pk=pk)
    session_key = f"course_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('academics:course_delete', pk=pk)
        request.session.pop(session_key, None)
        obj.delete()
        messages.success(request, 'Course deleted.')
        return redirect('academics:course_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'common/confirm_delete.html', {
        'object_name': str(obj),
        'object_details': {'Name': obj.name, 'Department': obj.department.name},
        'confirm_code': code,
        'cancel_url': reverse('academics:course_list'),
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def year_list(request):
    years = Year.objects.select_related('course', 'course__department').all()
    if request.user.role == 'HOD':
        dept = request.user.hod_departments.first()
        if dept:
            years = years.filter(course__department=dept)
    return render(request, 'academics/year_list.html', {'years': years})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def year_create(request):
    if request.method == 'POST':
        form = YearForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Year created.')
            return redirect('academics:year_list')
    else:
        form = YearForm()
    return render(request, 'academics/year_form.html', {'form': form, 'title': 'Add Year'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def year_update(request, pk):
    obj = get_object_or_404(Year, pk=pk)
    if request.method == 'POST':
        form = YearForm(request.POST, instance=obj)
        if form.is_valid():
            form.save()
            messages.success(request, 'Year updated.')
            return redirect('academics:year_list')
    else:
        form = YearForm(instance=obj)
    return render(request, 'academics/year_form.html', {'form': form, 'title': 'Edit Year'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def year_delete(request, pk):
    obj = get_object_or_404(Year, pk=pk)
    session_key = f"year_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('academics:year_delete', pk=pk)
        request.session.pop(session_key, None)
        obj.delete()
        messages.success(request, 'Year deleted.')
        return redirect('academics:year_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'common/confirm_delete.html', {
        'object_name': str(obj),
        'object_details': {'Name': str(obj), 'Course': obj.course.name},
        'confirm_code': code,
        'cancel_url': reverse('academics:year_list'),
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD', 'CLASS_ADVISOR')
def section_list(request):
    sections = Section.objects.select_related('year', 'year__course', 'year__course__department', 'class_advisor').all()
    if request.user.role == 'HOD':
        dept = request.user.hod_departments.first()
        if dept:
            sections = sections.filter(year__course__department=dept)
    return render(request, 'academics/section_list.html', {
        'sections': sections,
        'departments': Department.objects.filter(is_active=True),
        'years': Year.objects.filter(is_active=True),
        'academic_years': AcademicYear.objects.all(),
    })


@login_required
def api_all_years(request):
    dept_id = request.GET.get("department_id")
    years = Year.objects.filter(is_active=True)
    if dept_id:
        years = years.filter(course__department_id=dept_id)
    years = years.order_by("course__name", "year_number").values(
        "id", "name", "year_number", "course__name", "course__department_id", "course__department__name"
    )
    return JsonResponse({"years": list(years)})


@login_required
def api_years_by_department(request):
    department_id = request.GET.get("department_id")
    years = Year.objects.filter(is_active=True)
    if department_id:
        years = years.filter(course__department_id=department_id)
    years = years.order_by("course__name", "year_number").values("id", "name", "course__name")
    return JsonResponse({"years": list(years)})


@login_required
def api_courses_by_department(request):
    department_id = request.GET.get("department_id")
    courses = Course.objects.filter(is_active=True)
    if department_id:
        courses = courses.filter(department_id=department_id)
    courses = courses.order_by("name").values("id", "name")
    return JsonResponse({"courses": list(courses)})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def section_create(request):
    user_role = request.user.role
    hod_dept = None
    if user_role == 'HOD':
        hod_dept = request.user.hod_departments.first()
    if request.method == 'POST':
        form = SectionForm(request.POST, user_role=user_role)
        if hod_dept:
            form.fields['department'].queryset = Department.objects.filter(pk=hod_dept.pk)
        else:
            form.fields['department'].queryset = Department.objects.filter(is_active=True).order_by('name')
        if form.is_valid():
            section = form.save()
            advisor_email = form.cleaned_data.get('advisor_email')
            if advisor_email:
                from django.contrib.auth import get_user_model
                User = get_user_model()
                advisor_user = User.objects.create_user(
                    email=advisor_email,
                    password=form.cleaned_data['advisor_password'],
                    first_name=form.cleaned_data.get('advisor_first_name', ''),
                    last_name=form.cleaned_data.get('advisor_last_name', ''),
                    role='CLASS_ADVISOR',
                )
                section.class_advisor = advisor_user
                section.save()
                from staff.models import StaffProfile
                import uuid
                StaffProfile.objects.create(
                    user=advisor_user,
                    employee_id=f'ADV{uuid.uuid4().hex[:6].upper()}',
                    department=section.year.course.department,
                    designation='Class Advisor',
                    is_active=True,
                )
            messages.success(request, 'Section created.')
            return redirect('academics:section_list')
    else:
        form = SectionForm(user_role=user_role)
        if hod_dept:
            form.fields['department'].queryset = Department.objects.filter(pk=hod_dept.pk)
            form.fields['department'].initial = hod_dept
        else:
            form.fields['department'].queryset = Department.objects.filter(is_active=True).order_by('name')
    return render(request, 'academics/section_form.html', {'form': form, 'section_obj': None, 'title': 'Add Section'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def section_update(request, pk):
    user_role = request.user.role
    obj = get_object_or_404(Section, pk=pk)
    if request.method == 'POST':
        form = SectionForm(request.POST, instance=obj, user_role=user_role)
        if user_role == 'HOD':
            dept = obj.year.course.department
            form.fields['department'].queryset = Department.objects.filter(pk=dept.pk)
        else:
            form.fields['department'].queryset = Department.objects.filter(is_active=True).order_by('name')
        if form.is_valid():
            section = form.save()
            advisor_email = form.cleaned_data.get('advisor_email')
            advisor_user = section.class_advisor
            if advisor_user and advisor_email:
                advisor_user.first_name = form.cleaned_data.get('advisor_first_name', advisor_user.first_name)
                advisor_user.last_name = form.cleaned_data.get('advisor_last_name', advisor_user.last_name)
                advisor_user.email = advisor_email
                new_password = form.cleaned_data.get('advisor_password')
                if new_password:
                    advisor_user.set_password(new_password)
                advisor_user.save()
            elif not advisor_user and advisor_email:
                from django.contrib.auth import get_user_model
                User = get_user_model()
                advisor_user = User.objects.create_user(
                    email=advisor_email,
                    password=form.cleaned_data['advisor_password'],
                    first_name=form.cleaned_data.get('advisor_first_name', ''),
                    last_name=form.cleaned_data.get('advisor_last_name', ''),
                    role='CLASS_ADVISOR',
                )
                section.class_advisor = advisor_user
                section.save()
                from staff.models import StaffProfile
                import uuid
                StaffProfile.objects.create(
                    user=advisor_user,
                    employee_id=f'ADV{uuid.uuid4().hex[:6].upper()}',
                    department=section.year.course.department,
                    designation='Class Advisor',
                    is_active=True,
                )
            messages.success(request, 'Section updated.')
            return redirect('academics:section_list')
    else:
        form = SectionForm(instance=obj, user_role=user_role)
        dept = obj.year.course.department
        if user_role == 'HOD':
            form.fields['department'].queryset = Department.objects.filter(pk=dept.pk)
        else:
            form.fields['department'].queryset = Department.objects.filter(is_active=True).order_by('name')
        form.fields['year'].queryset = Year.objects.filter(pk=obj.year.pk)
    return render(request, 'academics/section_form.html', {'form': form, 'section_obj': obj, 'title': 'Edit Section'})


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'HOD')
def section_delete(request, pk):
    obj = get_object_or_404(Section, pk=pk)
    session_key = f"section_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('academics:section_delete', pk=pk)
        request.session.pop(session_key, None)
        advisor = obj.class_advisor
        obj.delete()
        if advisor and request.user.role != 'HOD':
            advisor.delete()
        messages.success(request, 'Section deleted.')
        return redirect('academics:section_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'common/confirm_delete.html', {
        'object_name': str(obj),
        'object_details': {'Section': obj.name, 'Year': str(obj.year)},
        'confirm_code': code,
        'cancel_url': reverse('academics:section_list'),
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL')
def placement_config_view(request):
    config = PlacementConfig.objects.filter(is_active=True).first()
    if request.method == 'POST':
        if config:
            form = PlacementConfigForm(request.POST, instance=config)
        else:
            form = PlacementConfigForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Placement configuration updated.')
            return redirect('academics:placement_config')
    else:
        form = PlacementConfigForm(instance=config) if config else PlacementConfigForm()
    return render(request, 'academics/placement_config.html', {'form': form, 'config': config})
