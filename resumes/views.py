import json
import re
from datetime import datetime

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.db.models import Q
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import ResumeForm, ResumeTemplateForm
from .models import Resume, ResumeTemplate, ResumeVersion


def _is_staff(user):
    return user.is_staff or user.is_superuser


def _is_placement_officer(user):
    return user.is_staff or (
        hasattr(user, "staff_profile") and user.staff_profile.role in ("PLACEMENT_OFFICER", "HOD", "SUPER_ADMIN")
    )


def _get_student(user):
    if hasattr(user, "student_profile"):
        return user.student_profile
    return None


# ---------------------------------------------------------------------------
# Resume CRUD
# ---------------------------------------------------------------------------

@login_required
def resume_list(request):
    from academics.models import Department

    user = request.user
    if _is_staff(user):
        resumes = Resume.objects.select_related(
            "student", "student__user", "template", "approved_by"
        ).all()

        search = request.GET.get("search", "")
        if search:
            resumes = resumes.filter(
                Q(title__icontains=search)
                | Q(student__user__first_name__icontains=search)
                | Q(student__user__last_name__icontains=search)
                | Q(student__register_number__icontains=search)
            )

        status_filter = request.GET.get("status", "")
        if status_filter == "approved":
            resumes = resumes.filter(is_approved=True)
        elif status_filter == "pending":
            resumes = resumes.filter(is_approved=False)
        elif status_filter == "draft":
            resumes = resumes.filter(is_approved=False)

        dept_filter = request.GET.get("department", "")
        if dept_filter:
            resumes = resumes.filter(student__department_id=dept_filter)

        ats_filter = request.GET.get("ats_score", "")
        if ats_filter == "high":
            resumes = resumes.filter(ats_score__gte=80)
        elif ats_filter == "medium":
            resumes = resumes.filter(ats_score__gte=60, ats_score__lt=80)
        elif ats_filter == "low":
            resumes = resumes.filter(ats_score__lt=60)

        departments = Department.objects.all()
        approved_count = resumes.filter(is_approved=True).count()
        pending_count = resumes.filter(is_approved=False).count()
        rejected_count = 0
        total_resumes = resumes.count()

        template_name = "resumes/resume_list_admin.html"
        context = {
            "resumes": resumes,
            "departments": departments,
            "approved_count": approved_count,
            "pending_count": pending_count,
            "rejected_count": rejected_count,
            "total_resumes": total_resumes,
        }
    else:
        student = _get_student(user)
        if student is None:
            messages.warning(request, "No student profile found.")
            resumes = Resume.objects.none()
        else:
            resumes = Resume.objects.filter(student=student).select_related(
                "template", "approved_by"
            )
        template_name = "resumes/resume_list.html"
        context = {
            "resumes": resumes,
            "approved_count": resumes.filter(is_approved=True).count(),
            "pending_count": resumes.filter(is_approved=False).count(),
            "primary_count": resumes.filter(is_primary=True).count(),
        }
    return render(request, template_name, context)


@login_required
def resume_create(request):
    student = _get_student(request.user)
    if student is None:
        messages.error(request, "You must have a student profile to create a resume.")
        return redirect("resumes:resume_list")

    if request.method == "POST":
        form = ResumeForm(request.POST)
        if form.is_valid():
            resume = form.save(commit=False)
            resume.student = student
            resume.version = 1
            resume.save()
            _create_version_snapshot(resume)
            messages.success(request, "Resume created successfully.")
            return redirect("resumes:resume_preview", pk=resume.pk)
    else:
        form = ResumeForm()
    return render(request, "resumes/resume_form.html", {"form": form, "action": "Create", "templates_list": ResumeTemplate.objects.filter(is_active=True)})


@login_required
def resume_edit(request, pk):
    resume = get_object_or_404(Resume, pk=pk)
    user = request.user
    student = _get_student(user)

    if not _is_staff(user) and resume.student != student:
        return HttpResponseForbidden("You do not have permission to edit this resume.")

    if request.method == "POST":
        form = ResumeForm(request.POST, instance=resume)
        if form.is_valid():
            resume = form.save(commit=False)
            resume.version += 1
            resume.ats_score = None
            resume.is_approved = False
            resume.approved_by = None
            resume.approved_at = None
            resume.save()
            _create_version_snapshot(resume)
            messages.success(request, "Resume updated successfully.")
            return redirect("resumes:resume_preview", pk=resume.pk)
    else:
        form = ResumeForm(instance=resume)

    education_json = json.dumps(resume.education_data) if resume.education_data else "[]"
    experience_json = json.dumps(resume.experience_data) if resume.experience_data else "[]"
    skills_json = json.dumps(resume.skills_data) if resume.skills_data else "[]"
    projects_json = json.dumps(resume.projects_data) if resume.projects_data else "[]"
    certifications_json = json.dumps(resume.certifications_data) if resume.certifications_data else "[]"
    languages_json = json.dumps(resume.languages_data) if resume.languages_data else "[]"

    return render(
        request,
        "resumes/resume_form.html",
        {
            "form": form,
            "resume": resume,
            "action": "Edit",
            "templates_list": ResumeTemplate.objects.filter(is_active=True),
            "education_json": education_json,
            "experience_json": experience_json,
            "skills_json": skills_json,
            "projects_json": projects_json,
            "certifications_json": certifications_json,
            "languages_json": languages_json,
        },
    )


@login_required
def resume_preview(request, pk):
    resume = get_object_or_404(
        Resume.objects.select_related("student", "student__user", "template", "approved_by"),
        pk=pk,
    )
    user = request.user
    student = _get_student(user)

    if not _is_staff(user) and resume.student != student:
        return HttpResponseForbidden("You do not have permission to view this resume.")

    return render(request, "resumes/resume_preview.html", {"resume": resume})


@login_required
def resume_download_pdf(request, pk):
    resume = get_object_or_404(Resume, pk=pk)
    user = request.user
    student = _get_student(user)

    if not _is_staff(user) and resume.student != student:
        return HttpResponseForbidden("You do not have permission to download this resume.")

    if resume.generated_pdf:
        response = HttpResponse(resume.generated_pdf.read(), content_type="application/pdf")
        filename = f"{resume.student}_resume_v{resume.version}.pdf"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    pdf_bytes = _generate_simple_pdf(resume)
    if pdf_bytes:
        filename = f"{resume.student}_resume_v{resume.version}.pdf"
        resume.generated_pdf.save(filename, ContentFile(pdf_bytes), save=True)
        _create_version_snapshot(resume)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response

    messages.warning(request, "PDF generation is not available. Please install a PDF library.")
    return redirect("resumes:resume_preview", pk=pk)


def _generate_simple_pdf(resume):
    import io

    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import inch
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf, pagesize=A4, topMargin=0.5 * inch, bottomMargin=0.5 * inch,
            leftMargin=0.75 * inch, rightMargin=0.75 * inch,
        )
        styles = getSampleStyleSheet()
        story = []

        story.append(Paragraph(resume.title, styles["Title"]))
        story.append(Spacer(1, 12))

        student = resume.student
        if hasattr(student, "user") and student.user:
            name = student.user.get_full_name() or student.user.email
            story.append(Paragraph(name, styles["Heading2"]))
        if hasattr(student, "phone_number") and student.phone_number:
            story.append(Paragraph(f"Phone: {student.phone_number}", styles["Normal"]))
        if hasattr(student, "user") and student.user and student.user.email:
            story.append(Paragraph(f"Email: {student.user.email}", styles["Normal"]))
        if hasattr(student, "department") and student.department:
            story.append(Paragraph(f"Department: {student.department}", styles["Normal"]))
        story.append(Spacer(1, 12))

        if resume.objective:
            story.append(Paragraph("Career Objective", styles["Heading2"]))
            story.append(Paragraph(resume.objective, styles["Normal"]))
            story.append(Spacer(1, 8))

        edu = resume.education_list
        if edu:
            story.append(Paragraph("Education", styles["Heading2"]))
            for item in edu:
                if isinstance(item, dict):
                    parts = []
                    for k in ("degree", "specialization", "institution", "university", "cgpa"):
                        if item.get(k):
                            parts.append(item[k])
                    line = " - ".join(parts) if parts else str(item)
                    story.append(Paragraph(f"\u2022 {line}", styles["Normal"]))
                else:
                    story.append(Paragraph(f"\u2022 {item}", styles["Normal"]))
            story.append(Spacer(1, 8))

        if resume.experience_data:
            story.append(Paragraph("Experience", styles["Heading2"]))
            for item in resume.experience_data:
                if isinstance(item, dict):
                    pos = item.get("position", "")
                    company = item.get("company", "")
                    line = f"{pos} at {company}" if pos and company else " - ".join(
                        f"{v}" for v in [pos, company, item.get("location", "")] if v
                    )
                    story.append(Paragraph(f"\u2022 {line}", styles["Normal"]))
                else:
                    story.append(Paragraph(f"\u2022 {item}", styles["Normal"]))
            story.append(Spacer(1, 8))

        if resume.skills_data:
            story.append(Paragraph("Skills", styles["Heading2"]))
            skill_names = []
            for s in resume.skills_data:
                if isinstance(s, dict):
                    skill_names.append(s.get("name", str(s)))
                else:
                    skill_names.append(str(s))
            story.append(Paragraph(", ".join(skill_names), styles["Normal"]))
            story.append(Spacer(1, 8))

        if resume.projects_data:
            story.append(Paragraph("Projects", styles["Heading2"]))
            for item in resume.projects_data:
                if isinstance(item, dict):
                    title = item.get("title", "")
                    desc = item.get("description", "")
                    line = f"{title}" + (f" - {desc}" if desc else "")
                    story.append(Paragraph(f"\u2022 {line}", styles["Normal"]))
                else:
                    story.append(Paragraph(f"\u2022 {item}", styles["Normal"]))
            story.append(Spacer(1, 8))

        if resume.certifications_data:
            story.append(Paragraph("Certifications", styles["Heading2"]))
            for item in resume.certifications_data:
                if isinstance(item, dict):
                    line = item.get("name", str(item))
                    if item.get("organization"):
                        line += f" - {item['organization']}"
                    story.append(Paragraph(f"\u2022 {line}", styles["Normal"]))
                else:
                    story.append(Paragraph(f"\u2022 {item}", styles["Normal"]))
            story.append(Spacer(1, 8))

        if resume.languages_data:
            story.append(Paragraph("Languages", styles["Heading2"]))
            lang_names = []
            for l in resume.languages_data:
                if isinstance(l, dict):
                    lang_names.append(l.get("name", str(l)))
                else:
                    lang_names.append(str(l))
            story.append(Paragraph(", ".join(lang_names), styles["Normal"]))
            story.append(Spacer(1, 8))

        if resume.achievements:
            story.append(Paragraph("Achievements", styles["Heading2"]))
            story.append(Paragraph(resume.achievements, styles["Normal"]))
            story.append(Spacer(1, 8))

        if resume.declaration:
            story.append(Paragraph("Declaration", styles["Heading2"]))
            story.append(Paragraph(resume.declaration, styles["Normal"]))

        doc.build(story)
        pdf_bytes = buf.getvalue()
        buf.close()
        return pdf_bytes if pdf_bytes else None
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Approval / Rejection
# ---------------------------------------------------------------------------

@login_required
@require_POST
def resume_approve(request, pk):
    if not _is_placement_officer(request.user):
        return HttpResponseForbidden("Only placement officers can approve resumes.")
    resume = get_object_or_404(Resume, pk=pk)
    resume.is_approved = True
    resume.approved_by = request.user
    resume.approved_at = timezone.now()
    resume.save()
    messages.success(request, f"Resume '{resume.title}' approved successfully.")
    return redirect("resumes:resume_list")


@login_required
@require_POST
def resume_reject(request, pk):
    if not _is_placement_officer(request.user):
        return HttpResponseForbidden("Only placement officers can reject resumes.")
    resume = get_object_or_404(Resume, pk=pk)
    resume.is_approved = False
    resume.approved_by = request.user
    resume.approved_at = timezone.now()
    resume.save()
    messages.info(request, f"Resume '{resume.title}' has been rejected.")
    return redirect("resumes:resume_list")


# ---------------------------------------------------------------------------
# Set Primary
# ---------------------------------------------------------------------------

@login_required
@require_POST
def resume_set_primary(request, pk):
    resume = get_object_or_404(Resume, pk=pk)
    user = request.user
    student = _get_student(user)

    if not _is_staff(user) and resume.student != student:
        return HttpResponseForbidden("You do not have permission.")

    resume.is_primary = True
    resume.save()
    messages.success(request, f"'{resume.title}' set as primary resume.")
    return redirect("resumes:resume_list")


# ---------------------------------------------------------------------------
# Templates
# ---------------------------------------------------------------------------

@login_required
def resume_templates_list(request):
    templates = ResumeTemplate.objects.filter(is_active=True)
    if _is_staff(request.user):
        if request.GET.get("all"):
            templates = ResumeTemplate.objects.all()
    return render(request, "resumes/templates_list.html", {"templates": templates})


# ---------------------------------------------------------------------------
# ATS Score Calculation
# ---------------------------------------------------------------------------

@login_required
def calculate_ats_score(request, pk):
    resume = get_object_or_404(Resume, pk=pk)
    user = request.user
    student = _get_student(user)

    if not _is_staff(user) and resume.student != student:
        return HttpResponseForbidden("You do not have permission.")

    score = _compute_ats_score(resume)
    resume.ats_score = score
    resume.save()

    if request.headers.get("Accept") == "application/json":
        return JsonResponse({"ats_score": score})

    messages.success(request, f"ATS Score calculated: {score}/100")
    return redirect("resumes:resume_preview", pk=pk)


def _compute_ats_score(resume):
    score = 0

    if resume.objective and len(resume.objective.strip()) >= 50:
        score += 15
    elif resume.objective and len(resume.objective.strip()) >= 20:
        score += 8

    if resume.education_data:
        edu = resume.education_data if isinstance(resume.education_data, list) else [resume.education_data]
        if len(edu) >= 1:
            score += 10
        if len(edu) >= 2:
            score += 5

    if resume.experience_data and len(resume.experience_data) > 0:
        score += 15

    if resume.skills_data and len(resume.skills_data) > 0:
        skill_count = len(resume.skills_data)
        if skill_count >= 5:
            score += 15
        elif skill_count >= 3:
            score += 10
        else:
            score += 5

    if resume.projects_data and len(resume.projects_data) > 0:
        score += 10

    if resume.certifications_data and len(resume.certifications_data) > 0:
        score += 5

    if resume.languages_data and len(resume.languages_data) > 0:
        score += 5

    if resume.achievements and len(resume.achievements.strip()) >= 30:
        score += 10

    if resume.declaration:
        score += 5

    full_text = _get_resume_full_text(resume)
    if len(full_text) >= 500:
        score += 5
    elif len(full_text) >= 300:
        score += 3

    return min(score, 100)


def _get_resume_full_text(resume):
    parts = [resume.objective or ""]
    parts.append(resume.achievements or "")
    parts.append(resume.declaration or "")

    for field_name in ["education_data", "experience_data", "skills_data", "projects_data",
                        "certifications_data", "languages_data"]:
        data = getattr(resume, field_name, None)
        if data:
            if isinstance(data, list):
                for item in data:
                    if isinstance(item, dict):
                        parts.append(" ".join(str(v) for v in item.values()))
                    else:
                        parts.append(str(item))
            elif isinstance(data, dict):
                parts.append(" ".join(str(v) for v in data.values()))
    return " ".join(parts)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _create_version_snapshot(resume):
    snapshot = {
        "title": resume.title,
        "objective": resume.objective,
        "education_data": resume.education_data,
        "experience_data": resume.experience_data,
        "skills_data": resume.skills_data,
        "projects_data": resume.projects_data,
        "certifications_data": resume.certifications_data,
        "languages_data": resume.languages_data,
        "achievements": resume.achievements,
        "declaration": resume.declaration,
    }
    ResumeVersion.objects.update_or_create(
        resume=resume,
        version_number=resume.version,
        defaults={
            "data_snapshot": snapshot,
            "pdf_file": resume.generated_pdf if resume.generated_pdf else None,
        },
    )
