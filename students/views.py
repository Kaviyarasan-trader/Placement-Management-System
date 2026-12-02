import csv
import io

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import (
    StudentForm,
    SemesterMarksForm,
    StudentSkillForm,
    StudentProjectForm,
    StudentCertificationForm,
    StudentCSVImportForm,
)
from .models import (
    Student,
    SemesterMarks,
    StudentSkill,
    StudentPlacementHistory,
)


def role_required(*allowed_roles):
    def decorator(view_func):
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("accounts:login")
            user_role = getattr(request.user, "role", None)
            if user_role not in allowed_roles and user_role != 'SUPER_ADMIN':
                messages.error(request, "You do not have permission to access this page.")
                return redirect("dashboard:main")
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "HOD", "CLASS_ADVISOR")
def student_list(request):
    queryset = Student.objects.filter(is_deleted=False).select_related(
        "user", "department", "course", "year", "section",
    )

    user_role = getattr(request.user, "role", None)
    if user_role == "HOD":
        hod_dept = request.user.hod_departments.first()
        if hod_dept:
            queryset = queryset.filter(department=hod_dept)
    elif user_role == "CLASS_ADVISOR":
        from academics.models import Section
        advised_sections = Section.objects.filter(class_advisor=request.user)
        queryset = queryset.filter(section__in=advised_sections)

    q = request.GET.get("q", "").strip()
    if q:
        queryset = queryset.filter(
            Q(register_number__icontains=q)
            | Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
            | Q(phone__icontains=q)
            | Q(roll_number__icontains=q)
        )
    dept = request.GET.get("department", "")
    if dept:
        queryset = queryset.filter(department_id=dept)
    year = request.GET.get("year", "")
    if year:
        queryset = queryset.filter(year_id=year)
    section = request.GET.get("section", "")
    if section:
        queryset = queryset.filter(section_id=section)
    status = request.GET.get("status", "")
    if status == "active":
        queryset = queryset.filter(is_active=True)
    elif status == "inactive":
        queryset = queryset.filter(is_active=False)
    elif status == "placed":
        placed_ids = StudentPlacementHistory.objects.filter(
            status="PLACED"
        ).values_list("student_id", flat=True)
        queryset = queryset.filter(id__in=placed_ids)

    paginator = Paginator(queryset, 25)
    page_number = request.GET.get("page")
    students = paginator.get_page(page_number)

    from academics.models import Department, Year, Section
    if user_role == "HOD":
        hod_dept = request.user.hod_departments.first()
        departments = Department.objects.filter(pk=hod_dept.pk) if hod_dept else Department.objects.none()
        years = Year.objects.filter(course__department=hod_dept) if hod_dept else Year.objects.none()
        sections = Section.objects.filter(year__course__department=hod_dept, is_active=True) if hod_dept else Section.objects.none()
    elif user_role == "CLASS_ADVISOR":
        advised_sections = Section.objects.filter(class_advisor=request.user)
        year_ids = advised_sections.values_list('year_id', flat=True)
        departments = Department.objects.filter(courses__years__id__in=year_ids).distinct()
        years = Year.objects.filter(id__in=year_ids).distinct()
        sections = advised_sections
    else:
        departments = Department.objects.filter(is_active=True)
        years = Year.objects.filter(is_active=True)
        sections = Section.objects.filter(is_active=True)
    context = {
        "students": students,
        "total_count": queryset.count(),
        "departments": departments,
        "years": years,
        "sections": sections,
    }
    return render(request, "students/student_list.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "HOD", "CLASS_ADVISOR")
def student_search(request):
    q = request.GET.get("q", "").strip()
    dept = request.GET.get("department", "")
    year = request.GET.get("year", "")
    section = request.GET.get("section", "")
    status = request.GET.get("status", "")
    queryset = Student.objects.filter(is_deleted=False).select_related(
        "user", "department", "course", "year", "section",
    )
    if q:
        queryset = queryset.filter(
            Q(register_number__icontains=q)
            | Q(user__first_name__icontains=q)
            | Q(user__last_name__icontains=q)
            | Q(phone__icontains=q)
            | Q(roll_number__icontains=q)
        )
    if dept:
        queryset = queryset.filter(department_id=dept)
    if year:
        queryset = queryset.filter(year_id=year)
    if section:
        queryset = queryset.filter(section_id=section)
    if status == "active":
        queryset = queryset.filter(is_active=True)
    elif status == "inactive":
        queryset = queryset.filter(is_active=False)

    user_role = getattr(request.user, "role", None)
    if user_role == "HOD":
        hod_dept = request.user.hod_departments.first()
        if hod_dept:
            queryset = queryset.filter(department=hod_dept)
    elif user_role == "CLASS_ADVISOR":
        from academics.models import Section as AdvSection
        advised_sections = AdvSection.objects.filter(class_advisor=request.user)
        queryset = queryset.filter(section__in=advised_sections)

    results = []
    for s in queryset[:50]:
        photo = s.profile_photo.url if s.profile_photo else ""
        results.append({
            "id": s.id,
            "register_number": s.register_number,
            "full_name": s.full_name,
            "department": s.department.name if s.department else "",
            "current_year": s.current_year or "",
            "section": s.section.name if s.section else "",
            "cgpa": str(s.cgpa) if s.cgpa else "N/A",
            "status": s.status,
            "status_display": s.get_status_display,
            "profile_photo": photo,
        })
    return JsonResponse({"results": results, "total": queryset.count()})


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "HOD", "CLASS_ADVISOR")
def student_create(request):
    from .forms import StudentCreateForm
    from academics.models import Department, Course, Year, Section

    if request.method == "POST":
        form = StudentCreateForm(request.POST, request.FILES)
        form.fields["department"].queryset = Department.objects.filter(is_active=True)
        dept_id = request.POST.get("department")
        course_id = request.POST.get("course")
        year_id = request.POST.get("year")
        if dept_id:
            form.fields["course"].queryset = Course.objects.filter(department_id=dept_id)
        if course_id:
            form.fields["year"].queryset = Year.objects.filter(course_id=course_id)
        if year_id:
            form.fields["section"].queryset = Section.objects.filter(year_id=year_id)

        if form.is_valid():
            from django.contrib.auth import get_user_model
            User = get_user_model()
            user = User.objects.create_user(
                email=form.cleaned_data["user_email"],
                password=form.cleaned_data["password"],
                first_name=form.cleaned_data["first_name"],
                last_name=form.cleaned_data["last_name"],
                role="STUDENT",
            )
            student = Student.objects.create(
                user=user,
                register_number=form.cleaned_data["register_number"],
                department=form.cleaned_data["department"],
                course=form.cleaned_data["course"],
                year=form.cleaned_data["year"],
                section=form.cleaned_data["section"],
                admission_date=form.cleaned_data["admission_date"],
                date_of_birth=form.cleaned_data["date_of_birth"],
                gender=form.cleaned_data["gender"],
                blood_group=form.cleaned_data.get("blood_group", ""),
                community=form.cleaned_data.get("community", ""),
                phone=form.cleaned_data["phone"],
                alternate_phone=form.cleaned_data.get("alternate_phone", ""),
                email=form.cleaned_data.get("personal_email", ""),
                address_line1=form.cleaned_data["address_line1"],
                address_line2=form.cleaned_data.get("address_line2", ""),
                city=form.cleaned_data["city"],
                state=form.cleaned_data["state"],
                pincode=form.cleaned_data["pincode"],
                profile_photo=form.cleaned_data.get("profile_photo"),
                signature=form.cleaned_data.get("signature"),
                sslc_percentage=form.cleaned_data.get("sslc_percentage"),
                sslc_year_of_passing=form.cleaned_data.get("sslc_year_of_passing"),
                sslc_board=form.cleaned_data.get("sslc_board", ""),
                hsc_percentage=form.cleaned_data.get("hsc_percentage"),
                hsc_year_of_passing=form.cleaned_data.get("hsc_year_of_passing"),
                hsc_board=form.cleaned_data.get("hsc_board", ""),
                diploma_percentage=form.cleaned_data.get("diploma_percentage"),
                diploma_year_of_passing=form.cleaned_data.get("diploma_year_of_passing"),
                ug_cgpa=form.cleaned_data.get("ug_cgpa"),
                ug_year_of_passing=form.cleaned_data.get("ug_year_of_passing"),
                arrear_status=form.cleaned_data.get("arrear_status", ""),
                arrear_count=form.cleaned_data.get("arrear_count") or 0,
                pan_number=form.cleaned_data.get("pan_number", ""),
                placement_willing=form.cleaned_data.get("placement_willing", True),
                placement_reason=form.cleaned_data.get("placement_reason", ""),
                is_active=form.cleaned_data.get("is_active", True),
                is_placement_eligible=form.cleaned_data.get("is_placement_eligible", True),
            )
            messages.success(request, f"Student {student.register_number} created successfully.")
            return redirect("students:student_detail", pk=student.pk)
    else:
        form = StudentCreateForm()

    context = {
        "form": form,
        "title": "Add New Student",
        "action": "Create",
    }
    return render(request, "students/student_form.html", context)


@login_required
def student_detail(request, pk):
    student = get_object_or_404(
        Student.objects.select_related("user", "department", "course", "year", "section"),
        pk=pk,
        is_deleted=False,
    )

    user_role = getattr(request.user, "role", None)
    if user_role == "STUDENT" and request.user != student.user:
        messages.error(request, "You do not have permission to view this profile.")
        return redirect("students:student_profile")

    semester_marks = student.semester_marks.select_related("semester").all()
    skills = student.skills.all()
    projects = student.projects.all()
    certifications = student.certifications.all()
    languages = student.languages.all()
    placement_histories = student.placement_histories.all()
    arrear_histories = student.arrear_histories.select_related("semester").all()

    context = {
        "student": student,
        "semester_marks": semester_marks,
        "skills": skills,
        "projects": projects,
        "certifications": certifications,
        "languages": languages,
        "placement_histories": placement_histories,
        "arrear_histories": arrear_histories,
    }
    return render(request, "students/student_detail.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "CLASS_ADVISOR")
def student_update(request, pk):
    student = get_object_or_404(Student, pk=pk, is_deleted=False)

    if request.method == "POST":
        form = StudentForm(request.POST, request.FILES, instance=student)
        if form.is_valid():
            form.save()
            messages.success(request, f"Student {student.register_number} updated successfully.")
            return redirect("students:student_detail", pk=student.pk)
    else:
        form = StudentForm(instance=student)

    context = {
        "form": form,
        "student": student,
        "title": f"Edit Student - {student.register_number}",
        "action": "Update",
    }
    return render(request, "students/student_form.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "CLASS_ADVISOR")
def student_confirm_delete(request, pk):
    import random
    import string
    student = get_object_or_404(Student, pk=pk, is_deleted=False)

    if request.user.role == "CLASS_ADVISOR":
        from academics.models import Section
        advisor_sections = Section.objects.filter(class_advisor=request.user)
        if not student.section or student.section not in advisor_sections:
            messages.error(request, "You do not have permission to delete this student.")
            return redirect("students:student_list")

    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    request.session[f"student_delete_code_{pk}"] = code
    return render(request, "students/student_confirm_delete.html", {
        "student": student,
        "confirm_code": code,
    })


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "CLASS_ADVISOR")
@require_POST
def student_delete(request, pk):
    student = get_object_or_404(Student, pk=pk, is_deleted=False)

    if request.user.role == "CLASS_ADVISOR":
        from academics.models import Section
        advisor_sections = Section.objects.filter(class_advisor=request.user)
        if not student.section or student.section not in advisor_sections:
            messages.error(request, "You do not have permission to delete this student.")
            return redirect("students:student_list")

    confirm_code = request.POST.get("confirm_code", "")
    stored_code = request.session.get(f"student_delete_code_{pk}", "")
    if confirm_code != stored_code:
        messages.error(request, "Invalid confirmation code. Please try again.")
        return redirect("students:student_confirm_delete", pk=pk)

    name = student.user.get_full_name()
    reg = student.register_number
    user = student.user
    del request.session[f"student_delete_code_{pk}"]
    user.delete()
    messages.success(request, f"Student {reg} ({name}) has been deleted permanently.")
    return redirect("students:student_list")


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "CLASS_ADVISOR")
def student_delete_all(request):
    from academics.models import Department, Section
    import random
    import string

    dept_filter = request.GET.get("department", "")
    section_filter = request.GET.get("section", "")

    students = Student.objects.filter(is_deleted=False)
    advisor_sections = None

    if request.user.role == "CLASS_ADVISOR":
        advisor_sections = Section.objects.filter(class_advisor=request.user)
        students = students.filter(section__in=advisor_sections)
    else:
        if dept_filter:
            students = students.filter(department_id=dept_filter)
        if section_filter:
            students = students.filter(section_id=section_filter)
    count = students.count()

    if request.method == "POST":
        confirm_code = request.POST.get("confirm_code", "")
        stored_code = request.session.get("student_delete_all_code", "")
        if confirm_code == stored_code:
            user_ids = list(students.values_list("user_id", flat=True))
            from accounts.models import User
            students.delete()
            User.objects.filter(pk__in=user_ids).delete()
            del request.session["student_delete_all_code"]
            messages.success(request, f"Successfully deleted {count} students permanently.")
            return redirect("students:student_list")
        else:
            messages.error(request, "Invalid confirmation code. Please try again.")
            url = reverse("students:student_delete_all")
            params = []
            if dept_filter:
                params.append(f"department={dept_filter}")
            if section_filter:
                params.append(f"section={section_filter}")
            if params:
                url += "?" + "&".join(params)
            return redirect(url)

    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    request.session["student_delete_all_code"] = code

    if request.user.role == "CLASS_ADVISOR":
        departments = Department.objects.filter(courses__years__sections__in=advisor_sections).distinct()
        sections = advisor_sections
    else:
        departments = Department.objects.filter(is_active=True)
        sections = Section.objects.filter(is_active=True)

    return render(request, "students/student_delete_all.html", {
        "count": count,
        "departments": departments,
        "sections": sections,
        "dept_filter": dept_filter,
        "section_filter": section_filter,
        "confirm_code": code,
        "advisor_sections": advisor_sections,
    })


@login_required
def api_sections_by_dept(request):
    department_id = request.GET.get("department_id")
    year_number = request.GET.get("year_number")
    year_id = request.GET.get("year_id")
    if not department_id:
        return JsonResponse({"sections": []})
    from academics.models import Section, Year
    years = Year.objects.filter(course__department_id=department_id)
    if year_id:
        years = years.filter(pk=year_id)
    elif year_number:
        years = years.filter(year_number=year_number)
    sections = Section.objects.filter(
        year__in=years, is_active=True
    ).order_by("year__year_number", "name").values(
        "id", "name", "year__name", "year__year_number"
    )
    return JsonResponse({"sections": list(sections)})


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "CLASS_ADVISOR")
def student_import(request):
    from academics.models import Department, Section
    empty_sections = Section.objects.none()
    advisor_section = None
    if request.user.role == "CLASS_ADVISOR":
        advisor_section = Section.objects.filter(class_advisor=request.user).first()
    if request.method == "POST":
        form = StudentCSVImportForm(request.POST, request.FILES)
        if advisor_section:
            form.fields["department"].queryset = Department.objects.filter(pk=advisor_section.year.course.department.pk)
            form.fields["section"].queryset = Section.objects.filter(pk=advisor_section.pk)
        else:
            form.fields["department"].queryset = Department.objects.filter(is_active=True).order_by("name")
            form.fields["section"].queryset = empty_sections
        if form.is_valid():
            uploaded_file = form.cleaned_data["csv_file"]
            filename = uploaded_file.name.lower()

            if filename.endswith((".xlsx", ".xls")):
                import openpyxl
                from datetime import datetime as dt, date as date_type
                wb = openpyxl.load_workbook(uploaded_file, read_only=True, data_only=True)
                ws = wb.active
                rows = []
                for row in ws.iter_rows(values_only=True):
                    converted = []
                    for cell in row:
                        if cell is None:
                            converted.append("")
                        elif isinstance(cell, dt):
                            converted.append(cell.strftime("%d-%m-%Y"))
                        elif isinstance(cell, date_type):
                            converted.append(cell.strftime("%d-%m-%Y"))
                        else:
                            converted.append(str(cell))
                    rows.append(converted)
                if not rows:
                    messages.error(request, "Excel file is empty.")
                    return redirect("students:student_import")
                header = rows[0]
                data_rows = rows[1:]
            else:
                decoded_file = uploaded_file.read().decode("utf-8-sig")
                io_string = io.StringIO(decoded_file)
                reader = csv.reader(io_string)
                header = next(reader, None)
                if not header:
                    messages.error(request, "CSV file is empty.")
                    return redirect("students:student_import")
                data_rows = list(reader)

            from django.contrib.auth import get_user_model
            from academics.models import Department, Course, Year, Section
            from datetime import datetime
            User = get_user_model()

            def find_col(name):
                clean = name.strip().lower().replace(".", "").replace(" ", "")
                for i, h in enumerate(header):
                    h_clean = h.strip().lower().replace(".", "").replace(" ", "")
                    if h_clean == clean:
                        return i
                for i, h in enumerate(header):
                    h_clean = h.strip().lower().replace(".", "").replace(" ", "")
                    if (clean.startswith(h_clean) or h_clean.startswith(clean)) and min(len(clean), len(h_clean)) >= max(len(clean), len(h_clean)) * 0.5:
                        return i
                clean_no_us = clean.replace("_", "")
                for i, h in enumerate(header):
                    h_clean = h.strip().lower().replace(".", "").replace(" ", "").replace("_", "")
                    if clean_no_us == h_clean:
                        return i
                for i, h in enumerate(header):
                    h_clean = h.strip().lower().replace(".", "").replace(" ", "").replace("_", "")
                    if (clean_no_us.startswith(h_clean) or h_clean.startswith(clean_no_us)) and min(len(clean_no_us), len(h_clean)) >= max(len(clean_no_us), len(h_clean)) * 0.5:
                        return i
                return None

            def find_col_after(name, after_idx):
                clean = name.strip().lower().replace(".", "").replace(" ", "")
                for i in range(after_idx + 1, len(header)):
                    h_clean = header[i].strip().lower().replace(".", "").replace(" ", "")
                    if h_clean == clean:
                        return i
                for i in range(after_idx + 1, len(header)):
                    h_clean = header[i].strip().lower().replace(".", "").replace(" ", "")
                    if (clean.startswith(h_clean) or h_clean.startswith(clean)) and min(len(clean), len(h_clean)) >= max(len(clean), len(h_clean)) * 0.5:
                        return i
                clean_no_us = clean.replace("_", "")
                for i in range(after_idx + 1, len(header)):
                    h_clean = header[i].strip().lower().replace(".", "").replace(" ", "").replace("_", "")
                    if clean_no_us == h_clean:
                        return i
                for i in range(after_idx + 1, len(header)):
                    h_clean = header[i].strip().lower().replace(".", "").replace(" ", "").replace("_", "")
                    if (clean_no_us.startswith(h_clean) or h_clean.startswith(clean_no_us)) and min(len(clean_no_us), len(h_clean)) >= max(len(clean_no_us), len(h_clean)) * 0.5:
                        return i
                return None

            def safe_get(row, col_idx):
                if col_idx is not None and col_idx < len(row):
                    return row[col_idx].strip()
                return ""

            idx_reg = find_col("Reg. no.")
            idx_name = find_col("Name")
            idx_lname = find_col("Last Name")
            idx_dob = find_col("D.O.B")
            idx_gender = find_col("Gender")
            idx_10th_pct = find_col("10th %")
            idx_10th_yop = find_col_after("YOP", idx_10th_pct) if idx_10th_pct is not None else None
            idx_10th_board = find_col_after("Board of Study", idx_10th_pct) if idx_10th_pct is not None else None
            idx_12th_pct = find_col("12th Percentage")
            idx_12th_yop = find_col_after("YOP", idx_12th_pct) if idx_12th_pct is not None else None
            idx_12th_board = find_col_after("Board of Study", idx_12th_pct) if idx_12th_pct is not None else None
            idx_diploma = find_col("Diploma Percentage")
            idx_diploma_yop = find_col_after("YOP", idx_diploma) if idx_diploma is not None else None
            idx_ug_cgpa = find_col("UG CGPA")
            idx_ug_yop = find_col_after("YOP", idx_ug_cgpa) if idx_ug_cgpa is not None else None
            idx_arrear_status = find_col("Arrear_status")
            idx_arrear_count = find_col("Arrear Count")
            idx_pan = find_col("PAN Card No")
            idx_phone = find_col("Mobile No.")
            idx_alt_phone = find_col("Alternative Mobile No.")
            idx_college_email = find_col("College Email ID")
            idx_personal_email = find_col("Personal Email ID")
            idx_district = find_col("District")
            idx_pincode = find_col("Pincode")
            idx_address = find_col("Full Address")
            idx_willing = find_col("Placement Willing")
            idx_reason = find_col("If Not, Reason")
            idx_branch = find_col("Branch")
            idx_degree = find_col("Degree")

            year_number = int(form.cleaned_data["year"]) if form.cleaned_data["year"] else 3
            selected_section = form.cleaned_data.get("section")

            YEAR_NAMES = {1: "I Year", 2: "II Year", 3: "III Year", 4: "IV Year"}

            created_count = 0
            updated_count = 0
            error_count = 0
            errors = []

            for row_num, row in enumerate(data_rows, start=2):
                try:
                    register_number = safe_get(row, idx_reg)
                    first_name = safe_get(row, idx_name).upper()
                    last_name = safe_get(row, idx_lname).upper()

                    if not register_number or not first_name:
                        error_count += 1
                        continue

                    existing_student = Student.objects.filter(register_number=register_number).first()

                    dob_str = safe_get(row, idx_dob)
                    dob = None
                    if dob_str:
                        for fmt in ("%d-%m-%Y", "%d/%m/%Y", "%Y-%m-%d"):
                            try:
                                dob = datetime.strptime(dob_str, fmt).date()
                                break
                            except ValueError:
                                continue

                    college_email = safe_get(row, idx_college_email)
                    personal_email = safe_get(row, idx_personal_email)
                    email = college_email or personal_email
                    if not email:
                        email = f"{register_number.lower()}@ksrcas.edu"

                    password = dob.strftime("%d-%m-%Y") if dob else register_number

                    if existing_student:
                        user = existing_student.user
                        user.email = email
                        user.first_name = first_name
                        user.last_name = last_name
                        user.set_password(password)
                        user.save()
                    else:
                        user = User.objects.create_user(
                            email=email,
                            password=password,
                            first_name=first_name,
                            last_name=last_name,
                            role="STUDENT",
                        )

                    gender_raw = safe_get(row, idx_gender).lower()
                    if gender_raw:
                        gender = "M" if "male" in gender_raw else "F" if "female" in gender_raw else "O"
                    else:
                        gender = ""

                    phone = safe_get(row, idx_phone).replace(" ", "")
                    alt_phone = safe_get(row, idx_alt_phone).replace(" ", "")

                    def parse_decimal(val):
                        val = val.strip().replace(" ", "")
                        if not val or val.upper() in ("NA", "NIL", "N/A", "ALL PASS"):
                            return None
                        try:
                            return float(val)
                        except ValueError:
                            return None

                    def parse_int(val):
                        val = val.strip().replace(" ", "")
                        if not val or val.upper() in ("NA", "NIL", "N/A"):
                            return None
                        try:
                            return int(float(val))
                        except ValueError:
                            return None

                    placement_willing_raw = safe_get(row, idx_willing).lower()
                    placement_willing = "yes" in placement_willing_raw

                    branch_name = safe_get(row, idx_branch).strip()
                    degree_name = safe_get(row, idx_degree).strip()

                    if selected_section:
                        section_obj = selected_section
                        dept = selected_section.year.course.department
                        course = selected_section.year.course
                        year_obj = selected_section.year
                    else:
                        if branch_name:
                            dept = Department.objects.filter(name__iexact=branch_name).first()
                            if not dept:
                                dept = Department.objects.create(
                                    name=branch_name.title(), code=branch_name[:5].upper(), is_active=True
                                )
                        else:
                            dept = None

                        if degree_name and dept:
                            course = Course.objects.filter(name__iexact=degree_name, department=dept).first()
                            if not course:
                                course = Course.objects.create(
                                    name=degree_name.upper(), code=degree_name[:5].upper(), department=dept, degree="Bachelor", is_active=True
                                )
                        else:
                            course = None

                        if course:
                            year_obj, _ = Year.objects.get_or_create(
                                course=course, year_number=year_number,
                                defaults={"name": YEAR_NAMES.get(year_number, f"Year {year_number}"), "is_active": True},
                            )
                            section_obj, _ = Section.objects.get_or_create(
                                year=year_obj, name="A",
                                defaults={"is_active": True},
                            )
                        else:
                            year_obj = None
                            section_obj = None

                    student_kwargs = {
                        "user": user,
                        "register_number": register_number,
                        "section": section_obj,
                        "department": dept,
                        "course": course,
                        "year": year_obj,
                    }

                    if dob:
                        student_kwargs["date_of_birth"] = dob
                    elif existing_student:
                        student_kwargs["date_of_birth"] = existing_student.date_of_birth
                    if gender:
                        student_kwargs["gender"] = gender
                    if phone:
                        student_kwargs["phone"] = phone
                    if alt_phone:
                        student_kwargs["alternate_phone"] = alt_phone
                    if personal_email:
                        student_kwargs["email"] = personal_email

                    addr = safe_get(row, idx_address)
                    if addr:
                        student_kwargs["address_line1"] = addr
                    district = safe_get(row, idx_district)
                    if district:
                        student_kwargs["city"] = district.upper()
                    pinc = safe_get(row, idx_pincode)
                    if pinc:
                        student_kwargs["pincode"] = pinc.replace(" ", "")

                    sslc_pct = parse_decimal(safe_get(row, idx_10th_pct))
                    if sslc_pct is not None:
                        student_kwargs["sslc_percentage"] = sslc_pct
                    sslc_yop = parse_int(safe_get(row, idx_10th_yop))
                    if sslc_yop is not None:
                        student_kwargs["sslc_year_of_passing"] = sslc_yop
                    sslc_br = safe_get(row, idx_10th_board)
                    if sslc_br:
                        student_kwargs["sslc_board"] = sslc_br

                    hsc_pct = parse_decimal(safe_get(row, idx_12th_pct))
                    if hsc_pct is not None:
                        student_kwargs["hsc_percentage"] = hsc_pct
                    hsc_yop = parse_int(safe_get(row, idx_12th_yop))
                    if hsc_yop is not None:
                        student_kwargs["hsc_year_of_passing"] = hsc_yop
                    hsc_br = safe_get(row, idx_12th_board)
                    if hsc_br:
                        student_kwargs["hsc_board"] = hsc_br

                    dip_pct = parse_decimal(safe_get(row, idx_diploma))
                    if dip_pct is not None:
                        student_kwargs["diploma_percentage"] = dip_pct
                    dip_yop = parse_int(safe_get(row, idx_diploma_yop))
                    if dip_yop is not None:
                        student_kwargs["diploma_year_of_passing"] = dip_yop

                    ug_cgpa = parse_decimal(safe_get(row, idx_ug_cgpa))
                    if ug_cgpa is not None:
                        student_kwargs["ug_cgpa"] = ug_cgpa
                    ug_yop = parse_int(safe_get(row, idx_ug_yop))
                    if ug_yop is not None:
                        student_kwargs["ug_year_of_passing"] = ug_yop

                    arrear_st = safe_get(row, idx_arrear_status)
                    student_kwargs["arrear_status"] = arrear_st.upper() if arrear_st else ""
                    arrear_ct = parse_int(safe_get(row, idx_arrear_count))
                    student_kwargs["arrear_count"] = arrear_ct if arrear_ct is not None else 0
                    student_kwargs["placement_willing"] = placement_willing
                    pan = safe_get(row, idx_pan)
                    if pan:
                        student_kwargs["pan_number"] = pan.upper()
                    reason = safe_get(row, idx_reason)
                    if reason:
                        student_kwargs["placement_reason"] = reason

                    if existing_student:
                        for key, val in student_kwargs.items():
                            setattr(existing_student, key, val)
                        existing_student.save()
                        updated_count += 1
                    else:
                        Student.objects.create(**student_kwargs)
                        created_count += 1
                except Exception as e:
                    errors.append(f"Row {row_num}: {str(e)}")
                    error_count += 1

            messages.success(request, f"Import complete: {created_count} created, {updated_count} updated, {error_count} skipped/errored.")
            if errors:
                for err in errors[:10]:
                    messages.warning(request, err)
            return redirect("students:student_list")
    else:
        from academics.models import Department
        form = StudentCSVImportForm()
        if advisor_section:
            form.fields["department"].queryset = Department.objects.filter(pk=advisor_section.year.course.department.pk)
            form.fields["department"].initial = advisor_section.year.course.department
            form.fields["section"].queryset = Section.objects.filter(pk=advisor_section.pk)
            form.fields["section"].initial = advisor_section
        else:
            form.fields["department"].queryset = Department.objects.filter(is_active=True).order_by("name")
            form.fields["section"].queryset = empty_sections

    context = {
        "form": form,
        "title": "Import Students from Placement Database",
        "advisor_section": advisor_section,
    }
    return render(request, "students/student_import.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER")
def student_export(request):
    queryset = Student.objects.filter(is_deleted=False).select_related(
        "user", "department", "course", "year", "section",
    )

    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="students_export.csv"'

    writer = csv.writer(response)
    writer.writerow([
        "Register Number",
        "Roll Number",
        "First Name",
        "Last Name",
        "Email",
        "Phone",
        "Department",
        "Course",
        "Year",
        "Section",
        "Gender",
        "Date of Birth",
        "Admission Date",
        "Community",
        "Address Line 1",
        "Address Line 2",
        "City",
        "State",
        "Pincode",
        "Is Active",
        "Is Placement Eligible",
    ])

    for student in queryset:
        writer.writerow([
            student.register_number,
            student.roll_number,
            student.user.first_name,
            student.user.last_name,
            student.user.email,
            student.phone,
            str(student.department),
            str(student.course),
            str(student.year),
            str(student.section),
            student.get_gender_display(),
            student.date_of_birth,
            student.admission_date,
            student.get_community_display(),
            student.address_line1,
            student.address_line2,
            student.city,
            student.state,
            student.pincode,
            student.is_active,
            student.is_placement_eligible,
        ])

    return response


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "HOD")
def semester_marks_list(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)
    marks = student.semester_marks.select_related("semester").all()

    context = {
        "student": student,
        "marks": marks,
    }
    return render(request, "students/semester_marks_list.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER")
def semester_marks_create(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)

    if request.method == "POST":
        form = SemesterMarksForm(request.POST)
        if form.is_valid():
            mark = form.save(commit=False)
            mark.student = student
            mark.save()
            messages.success(request, "Semester marks added successfully.")
            return redirect("students:semester_marks_list", student_pk=student.pk)
    else:
        form = SemesterMarksForm(initial={"student": student})

    context = {
        "form": form,
        "student": student,
        "title": f"Add Semester Marks - {student.register_number}",
    }
    return render(request, "students/semester_marks_form.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER")
def semester_marks_update(request, student_pk, pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)
    mark = get_object_or_404(SemesterMarks, pk=pk, student=student)

    if request.method == "POST":
        form = SemesterMarksForm(request.POST, instance=mark)
        if form.is_valid():
            form.save()
            messages.success(request, "Semester marks updated successfully.")
            return redirect("students:semester_marks_list", student_pk=student.pk)
    else:
        form = SemesterMarksForm(instance=mark)

    context = {
        "form": form,
        "student": student,
        "mark": mark,
        "title": f"Update Semester Marks - {student.register_number}",
    }
    return render(request, "students/semester_marks_form.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "HOD")
def student_skills_list(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)
    skills = student.skills.all()

    context = {
        "student": student,
        "skills": skills,
        "expert_count": skills.filter(proficiency="EXPERT").count(),
        "advanced_count": skills.filter(proficiency="ADVANCED").count(),
        "intermediate_count": skills.filter(proficiency="INTERMEDIATE").count(),
        "beginner_count": skills.filter(proficiency="BEGINNER").count(),
    }
    return render(request, "students/student_skills_list.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER")
def student_skill_add(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)

    if request.method == "POST":
        form = StudentSkillForm(request.POST, request.FILES)
        if form.is_valid():
            skill = form.save(commit=False)
            skill.student = student
            skill.save()
            messages.success(request, "Skill added successfully.")
            return redirect("students:student_skills_list", student_pk=student.pk)
    else:
        form = StudentSkillForm()

    context = {
        "form": form,
        "student": student,
        "title": f"Add Skill - {student.register_number}",
    }
    return render(request, "students/student_skill_form.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER")
def student_skill_confirm_delete(request, student_pk, pk):
    import random, string
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)
    skill = get_object_or_404(StudentSkill, pk=pk, student=student)
    code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    request.session[f"skill_delete_{pk}"] = code
    return render(request, "students/skill_confirm_delete.html", {
        "student": student,
        "skill": skill,
        "confirm_code": code,
    })


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER")
@require_POST
def student_skill_delete(request, student_pk, pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)
    skill = get_object_or_404(StudentSkill, pk=pk, student=student)
    confirm_code = request.POST.get("confirm_code", "")
    stored_code = request.session.get(f"skill_delete_{pk}", "")
    if confirm_code != stored_code:
        messages.error(request, "Invalid confirmation code. Please try again.")
        return redirect("students:student_skill_confirm_delete", student_pk=student_pk, pk=pk)
    del request.session[f"skill_delete_{pk}"]
    skill_name = skill.skill_name
    skill.delete()
    messages.success(request, f"Skill '{skill_name}' deleted successfully.")
    return redirect("students:student_skills_list", student_pk=student.pk)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "HOD")
def student_projects_list(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)
    projects = student.projects.all()

    context = {
        "student": student,
        "projects": projects,
    }
    return render(request, "students/student_projects_list.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER")
def student_project_add(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)

    if request.method == "POST":
        form = StudentProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.student = student
            project.save()
            messages.success(request, "Project added successfully.")
            return redirect("students:student_projects_list", student_pk=student.pk)
    else:
        form = StudentProjectForm()

    context = {
        "form": form,
        "student": student,
        "title": f"Add Project - {student.register_number}",
    }
    return render(request, "students/student_project_form.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER", "HOD")
def student_certifications_list(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)
    certifications = student.certifications.all()

    context = {
        "student": student,
        "certifications": certifications,
    }
    return render(request, "students/student_certifications_list.html", context)


@login_required
@role_required("SUPER_ADMIN", "PLACEMENT_OFFICER")
def student_certification_add(request, student_pk):
    student = get_object_or_404(Student, pk=student_pk, is_deleted=False)

    if request.method == "POST":
        form = StudentCertificationForm(request.POST, request.FILES)
        if form.is_valid():
            cert = form.save(commit=False)
            cert.student = student
            cert.save()
            messages.success(request, "Certification added successfully.")
            return redirect("students:student_certifications_list", student_pk=student.pk)
    else:
        form = StudentCertificationForm()

    context = {
        "form": form,
        "student": student,
        "title": f"Add Certification - {student.register_number}",
    }
    return render(request, "students/student_certification_form.html", context)


@login_required
@role_required("STUDENT")
def student_profile_view(request):
    student = (
        Student.objects.select_related("user", "department", "course", "year", "section")
        .filter(user=request.user, is_deleted=False)
        .first()
    )
    if student is None:
        messages.info(request, "No student profile is linked to your account.")
        return redirect("dashboard:main")

    semester_marks = student.semester_marks.select_related("semester").all()
    skills = student.skills.all()
    projects = student.projects.all()
    certifications = student.certifications.all()
    languages = student.languages.all()
    placement_histories = student.placement_histories.all()
    arrear_histories = student.arrear_histories.select_related("semester").all()

    context = {
        "student": student,
        "semester_marks": semester_marks,
        "skills": skills,
        "projects": projects,
        "certifications": certifications,
        "languages": languages,
        "placement_histories": placement_histories,
        "arrear_histories": arrear_histories,
    }
    return render(request, "students/student_profile_view.html", context)
