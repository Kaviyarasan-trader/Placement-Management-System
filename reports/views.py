import csv
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from accounts.decorators import role_required
from students.models import Student
from placements.models import PlacementResult, PlacementDrive
from companies.models import Company
from academics.models import Department


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def report_dashboard(request):
    return render(request, 'reports/report_dashboard.html')


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER', 'HOD')
def student_report(request):
    students = Student.objects.filter(is_active=True, is_deleted=False).select_related(
        'user', 'department', 'year', 'section'
    )
    dept = request.GET.get('department', '')
    year = request.GET.get('year', '')
    section = request.GET.get('section', '')
    if dept:
        students = students.filter(department_id=dept)
    if year:
        students = students.filter(year_id=year)
    if section:
        students = students.filter(section_id=section)
    departments = Department.objects.filter(is_active=True)
    return render(request, 'reports/student_report.html', {
        'students': students, 'departments': departments,
        'selected_dept': dept, 'selected_year': year, 'selected_section': section,
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def department_report(request):
    from academics.models import AcademicYear
    from students.models import SemesterMarks

    dept_id = request.GET.get('department', '')
    year_name = request.GET.get('academic_year', '')

    all_departments = Department.objects.filter(is_active=True).order_by('name')
    departments = all_departments
    if dept_id:
        departments = departments.filter(id=dept_id)

    students = list(
        Student.objects.filter(is_deleted=False)
        .only('id', 'department_id', 'is_active')
    )
    students_by_dept = {}
    for s in students:
        students_by_dept.setdefault(s.department_id, []).append(s)

    # Latest semester CGPA per student, in a single query.
    latest_cgpa = {}
    marks = (
        SemesterMarks.objects.filter(student_id__in=[s.id for s in students])
        .select_related('semester')
        .order_by('student_id', '-semester__semester_number')
    )
    for m in marks:
        if m.student_id not in latest_cgpa:
            latest_cgpa[m.student_id] = m.cgpa

    # Placement drives optionally scoped to the selected academic year.
    drives_qs = PlacementDrive.objects.all()
    if year_name:
        drives_qs = drives_qs.filter(academic_year__year_name=year_name)

    results = list(
        PlacementResult.objects.filter(result='SELECTED', drive__in=drives_qs)
        .values_list('student_id', 'package_offered')
    )
    student_dept = {s.id: s.department_id for s in students}
    placed_by_dept = {}
    packages_by_dept = {}
    for student_id, package in results:
        d_id = student_dept.get(student_id)
        if d_id is None:
            continue
        placed_by_dept.setdefault(d_id, set()).add(student_id)
        if package is not None:
            packages_by_dept.setdefault(d_id, []).append(package)

    departments_data = []
    total_students = 0
    total_placed = 0
    all_cgpa = []

    for dept in departments:
        dept_students = students_by_dept.get(dept.id, [])
        total = len(dept_students)
        active = sum(1 for s in dept_students if s.is_active)
        placed_ids = placed_by_dept.get(dept.id, set())
        placed = len(placed_ids)
        rate = round(placed / total * 100, 1) if total else 0

        dept_cgpa = [latest_cgpa[s.id] for s in dept_students if s.id in latest_cgpa]
        all_cgpa.extend(dept_cgpa)
        avg_cgpa = round(sum(dept_cgpa) / len(dept_cgpa), 2) if dept_cgpa else 0

        pkgs = packages_by_dept.get(dept.id, [])
        avg_package = round(sum(pkgs) / len(pkgs), 2) if pkgs else 0
        highest_package = max(pkgs) if pkgs else 0

        total_students += total
        total_placed += placed

        departments_data.append({
            'name': dept.name,
            'total_students': total,
            'active_students': active,
            'placed_students': placed,
            'placement_rate': rate,
            'avg_cgpa': avg_cgpa,
            'avg_package': avg_package,
            'highest_package': highest_package,
        })

    avg_placement_rate = (
        f"{round(total_placed / total_students * 100, 1)}%" if total_students else "0%"
    )
    avg_cgpa_overall = round(sum(all_cgpa) / len(all_cgpa), 2) if all_cgpa else 0

    academic_years = AcademicYear.objects.order_by('-year_name')

    return render(request, 'reports/department_report.html', {
        'departments': all_departments,
        'departments_data': departments_data,
        'academic_years': academic_years,
        'total_students': total_students,
        'avg_placement_rate': avg_placement_rate,
        'avg_cgpa': avg_cgpa_overall,
    })


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def placement_report(request):
    drives = PlacementDrive.objects.select_related('company').all()
    results = PlacementResult.objects.select_related('student', 'drive', 'drive__company').all()
    total_selected = results.filter(result='SELECTED').count()
    total_rejected = results.filter(result='REJECTED').count()
    total_pending = results.filter(result='PENDING').count()
    context = {
        'drives': drives,
        'results': results,
        'total_selected': total_selected,
        'total_rejected': total_rejected,
        'total_pending': total_pending,
    }
    return render(request, 'reports/placement_report.html', context)


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def naac_report(request):
    total_students = Student.objects.filter(is_active=True, is_deleted=False).count()
    total_placed = PlacementResult.objects.filter(result='SELECTED').values('student').distinct().count()
    placement_rate = round((total_placed / total_students * 100), 1) if total_students else 0
    total_companies = Company.objects.filter(is_active=True).count()
    context = {
        'total_students': total_students,
        'total_placed': total_placed,
        'placement_rate': placement_rate,
        'total_companies': total_companies,
        'criteria': [
            {'id': '1.1', 'title': 'Curricular Aspects', 'value': 'To be updated'},
            {'id': '2.1', 'title': 'Teaching-Learning', 'value': f'{total_students} students enrolled'},
            {'id': '3.1', 'title': 'Research & Innovation', 'value': 'To be updated'},
            {'id': '4.1', 'title': 'Infrastructure', 'value': 'To be updated'},
            {'id': '5.1', 'title': 'Student Support', 'value': f'{total_placed} students placed ({placement_rate}%)'},
            {'id': '6.1', 'title': 'Governance', 'value': f'{total_companies} partner companies'},
            {'id': '7.1', 'title': 'Institutional Values', 'value': 'To be updated'},
        ],
    }
    return render(request, 'reports/naac_report.html', context)


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def nirf_report(request):
    total_students = Student.objects.filter(is_active=True, is_deleted=False).count()
    total_placed = PlacementResult.objects.filter(result='SELECTED').values('student').distinct().count()
    placement_rate = round((total_placed / total_students * 100), 1) if total_students else 0
    context = {
        'total_students': total_students,
        'total_placed': total_placed,
        'placement_rate': placement_rate,
        'metrics': [
            {'name': 'Total Students', 'value': total_students},
            {'name': 'Students Placed', 'value': total_placed},
            {'name': 'Placement Percentage', 'value': f'{placement_rate}%'},
            {'name': 'Median Salary', 'value': 'To be calculated'},
            {'name': 'Higher Studies', 'value': 'To be updated'},
        ],
    }
    return render(request, 'reports/nirf_report.html', context)


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def export_students_excel(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="students_report.csv"'
    writer = csv.writer(response)
    writer.writerow(['Reg No', 'Name', 'Department', 'Year', 'Section', 'Email', 'Phone', 'CGPA', 'Status'])
    students = Student.objects.filter(is_active=True, is_deleted=False).select_related(
        'user', 'department', 'year', 'section'
    )
    for s in students:
        cgpa = ''
        marks = s.semester_marks.order_by('-semester__semester_number').first()
        if marks:
            cgpa = str(marks.cgpa)
        writer.writerow([
            s.register_number, s.user.get_full_name(),
            s.department.name if s.department else '',
            str(s.year) if s.year else '',
            str(s.section) if s.section else '',
            s.user.email, s.phone, cgpa,
            'Active' if s.is_active else 'Inactive',
        ])
    return response


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def export_placements_excel(request):
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = 'attachment; filename="placements_report.csv"'
    writer = csv.writer(response)
    writer.writerow(['Student', 'Reg No', 'Department', 'Company', 'Designation', 'Package (LPA)', 'Status', 'Offer Date'])
    results = PlacementResult.objects.select_related('student', 'student__user', 'student__department', 'drive', 'drive__company').all()
    for r in results:
        writer.writerow([
            r.student.user.get_full_name(), r.student.register_number,
            r.student.department.name if r.student.department else '',
            r.drive.company.name, r.designation_offered,
            str(r.package_offered) if r.package_offered else '',
            r.result, str(r.offer_date) if r.offer_date else '',
        ])
    return response
