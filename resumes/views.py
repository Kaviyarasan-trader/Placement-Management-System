import copy
import json
import re

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.db.models import Q
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from students.models import Student

from .document import (
    TEMPLATE_STYLE_KEYS,
    builder_section_rows,
    context_from_post,
    context_from_resume,
    html_to_pdf,
    normalize_personal,
    render_document,
    render_resume_html,
    student_defaults,
    student_education_initial,
    student_meta,
)
from .forms import ResumeForm
from .models import Resume, ResumeTemplate, ResumeVersion

BUILTIN_TEMPLATES = [
    ("modern", "Modern Professional", "Clean modern layout with strong section headings, ideal for most students and freshers."),
    ("classic", "Classic Minimal", "Simple single-column ATS-friendly layout with clear typography and spacing."),
    ("two_column", "Professional Two-Column", "Balanced two-column design with skills and details in a side panel."),
    ("elegant", "Elegant Corporate", "Refined corporate style with polished headings and professional presentation."),
    ("fresh", "Fresh Graduate", "Student-focused layout emphasizing education, projects, skills, and potential."),
    ("executive", "Executive Sidebar", "Dark sidebar layout for experienced candidates with a strong professional profile."),
    ("minimal", "Minimal Clean", "Ultra-clean monochrome layout with generous whitespace and crisp typography."),
]


def _ensure_builtin_templates():
    for slug, name, desc in BUILTIN_TEMPLATES:
        ResumeTemplate.objects.get_or_create(
            slug=slug,
            defaults={"name": name, "description": desc, "is_active": True, "template_file": ""},
        )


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


def _student_personal_data(student):
    return student_defaults(student)


def _resume_personal(resume):
    return normalize_personal(
        resume.personal_data if isinstance(resume.personal_data, dict) else {},
        getattr(resume, "student", None),
    )


def _template_style(resume, request=None):
    if request:
        override = request.GET.get("style") or request.POST.get("style")
        if override in TEMPLATE_STYLE_KEYS:
            return override
    tpl = getattr(resume, "template", None)
    if tpl:
        return tpl.style_key
    return "modern"


def _style_from_post(post):
    template_id = post.get("template")
    if template_id:
        tpl = ResumeTemplate.objects.filter(pk=template_id, is_active=True).first()
        if tpl:
            return tpl.style_key
    style = post.get("style")
    if style in TEMPLATE_STYLE_KEYS:
        return style
    return "modern"


def _style_label(style_key):
    return dict((slug, name) for slug, name, _ in BUILTIN_TEMPLATES).get(style_key, "Modern Professional")


def _unique_resume_title(student, desired, exclude_pk=None):
    desired = (desired or "My Resume").strip()[:300] or "My Resume"
    title = desired
    suffix = 2
    while Resume.objects.filter(student=student, title=title).exclude(pk=exclude_pk).exists():
        title = f"{desired} {suffix}"[:300]
        suffix += 1
    return title


def _json_for_js(value):
    """Serialise values for inline <script> blocks without breaking out of them."""
    return (
        json.dumps(value, ensure_ascii=False)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def _can_access_resume(user, resume):
    if _is_staff(user):
        return True
    student = _get_student(user)
    return student is not None and resume.student_id == student.pk


def _preview_student(request):
    """Resolve the student for a live preview without ever crossing user boundaries."""
    student = _get_student(request.user)
    if student is not None:
        return student
    if _is_staff(request.user):
        student_id = request.POST.get("student_id")
        if student_id:
            return Student.objects.filter(pk=student_id).first()
    return None


# ---------------------------------------------------------------------------
# Resume CRUD / My Resumes
# ---------------------------------------------------------------------------

@login_required
def resume_list(request):
    from academics.models import Department

    _ensure_builtin_templates()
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

        context = {
            "resumes": resumes,
            "departments": Department.objects.all(),
            "approved_count": resumes.filter(is_approved=True).count(),
            "pending_count": resumes.filter(is_approved=False).count(),
            "rejected_count": 0,
            "total_resumes": resumes.count(),
        }
        template_name = "resumes/resume_list_admin.html"
    else:
        student = _get_student(user)
        if student is None:
            messages.warning(request, "No student profile found.")
            resumes = Resume.objects.none()
        else:
            resumes = Resume.objects.filter(student=student).select_related("template", "approved_by")
        context = {
            "resumes": resumes,
            "approved_count": resumes.filter(is_approved=True).count(),
            "pending_count": resumes.filter(is_approved=False).count(),
            "primary_count": resumes.filter(is_primary=True).count(),
            "templates_count": ResumeTemplate.objects.filter(is_active=True).count(),
        }
        template_name = "resumes/resume_list.html"
    return render(request, template_name, context)


def _resume_builder_context(request, form, student, action, resume=None, selected_template=""):
    templates_list = list(ResumeTemplate.objects.filter(is_active=True))
    if resume is not None:
        education_json = resume.education_data if isinstance(resume.education_data, list) else resume.education_list
        experience_json = resume.experience_data or []
        projects_json = resume.projects_data or []
        certifications_json = resume.certifications_data or []
        languages_json = resume.languages_data or []
        skills_json = resume.skills_data or []
        student_obj = resume.student
        selected_template = selected_template or str(resume.template_id or "")
    else:
        education_json = student_education_initial(student)
        experience_json = []
        projects_json = []
        certifications_json = []
        languages_json = []
        skills_json = []
        student_obj = student
    style_key = "modern"
    if selected_template:
        tpl = next((item for item in templates_list if str(item.pk) == str(selected_template)), None)
        if tpl:
            style_key = tpl.style_key
    if request.method == "POST":
        order_source = request.POST.get("section_order")
        hidden_source = request.POST.get("hidden_sections")
    elif resume is not None:
        order_source = resume.section_order
        hidden_source = resume.hidden_sections
    else:
        order_source = []
        hidden_source = []
    section_rows = builder_section_rows(order_source, hidden_source)
    return {
        "form": form,
        "resume": resume,
        "action": action,
        "templates_list": templates_list,
        "templates_map": _json_for_js({str(tpl.id): tpl.style_key for tpl in templates_list}),
        "student_meta": _json_for_js(student_meta(student_obj)),
        "student_id": student_obj.pk if student_obj else "",
        "erp_profile_json": _json_for_js(student_defaults(student_obj)),
        "erp_education_json": _json_for_js(student_education_initial(student_obj)),
        "education_json": _json_for_js(education_json or []),
        "experience_json": _json_for_js(experience_json or []),
        "skills_json": _json_for_js(skills_json or []),
        "projects_json": _json_for_js(projects_json or []),
        "certifications_json": _json_for_js(certifications_json or []),
        "languages_json": _json_for_js(languages_json or []),
        "selected_template": str(selected_template or ""),
        "selected_style": style_key,
        "section_rows": section_rows,
        "live_preview_url": reverse("resumes:resume_live_preview"),
        "is_create": resume is None,
        "max_entries": 20,
    }


@login_required
def resume_create(request):
    student = _get_student(request.user)
    if student is None:
        messages.error(request, "You must have a student profile to create a resume.")
        return redirect("resumes:resume_list")

    _ensure_builtin_templates()
    template_id = request.GET.get("template") or request.POST.get("template") or ""
    initial = {"personal_data": _student_personal_data(student)}
    if template_id:
        initial["template"] = template_id

    if request.method == "POST":
        form = ResumeForm(request.POST)
        if form.is_valid():
            resume = form.save(commit=False)
            resume.student = student
            resume.version = 1
            resume.is_primary = not Resume.objects.filter(student=student).exists()
            raw_title = (request.POST.get("title") or "").strip()
            if not raw_title or raw_title.lower() == "my resume":
                resume.title = _unique_resume_title(student, raw_title or "My Resume")
            if not resume.personal_data:
                resume.personal_data = _student_personal_data(student)
            try:
                resume.save()
                _create_version_snapshot(resume)
                if request.POST.get("save_mode") == "draft":
                    messages.success(request, "Draft saved. You can continue editing at any time.")
                    step = request.POST.get("current_step", "1")
                    return redirect(f"{reverse('resumes:resume_edit', args=[resume.pk])}?step={step}")
                messages.success(request, "Resume saved successfully. Your preview is ready to download.")
                return redirect("resumes:resume_preview", pk=resume.pk)
            except Exception as exc:
                if "unique" in str(exc).lower():
                    form.add_error("title", "You already have a resume with this title. Please choose a different title.")
                else:
                    messages.error(request, f"Could not save resume: {exc}")
    else:
        form = ResumeForm(initial=initial)

    context = _resume_builder_context(request, form, student, "Create", selected_template=template_id)
    return render(request, "resumes/resume_form.html", context)


@login_required
def resume_edit(request, pk):
    resume = get_object_or_404(
        Resume.objects.select_related("student", "student__user", "template"),
        pk=pk,
    )
    if not _can_access_resume(request.user, resume):
        return HttpResponseForbidden("You do not have permission to edit this resume.")

    _ensure_builtin_templates()

    if request.method == "POST":
        form = ResumeForm(request.POST, instance=resume)
        if form.is_valid():
            resume = form.save(commit=False)
            if not (request.POST.get("title") or "").strip():
                resume.title = _unique_resume_title(resume.student, "My Resume", exclude_pk=resume.pk)
            resume.version += 1
            resume.ats_score = None
            resume.is_approved = False
            resume.approved_by = None
            resume.approved_at = None
            if resume.generated_pdf:
                try:
                    resume.generated_pdf.delete(save=False)
                except Exception:
                    pass
                resume.generated_pdf = None
            try:
                resume.save()
                _create_version_snapshot(resume)
                if request.POST.get("save_mode") == "draft":
                    messages.success(request, "Draft saved successfully.")
                    step = request.POST.get("current_step", "1")
                    return redirect(f"{reverse('resumes:resume_edit', args=[resume.pk])}?step={step}")
                messages.success(request, "Resume updated successfully.")
                return redirect("resumes:resume_preview", pk=resume.pk)
            except Exception as exc:
                if "unique" in str(exc).lower():
                    form.add_error("title", "You already have a resume with this title. Please choose a different title.")
                else:
                    messages.error(request, f"Could not update resume: {exc}")
    else:
        form = ResumeForm(instance=resume)

    context = _resume_builder_context(
        request, form, resume.student, "Edit", resume=resume,
        selected_template=str(resume.template_id or ""),
    )
    context["current_step"] = request.GET.get("step", "1")
    return render(request, "resumes/resume_form.html", context)


@login_required
def resume_preview(request, pk):
    resume = get_object_or_404(
        Resume.objects.select_related("student", "student__user", "template", "approved_by"),
        pk=pk,
    )
    if not _can_access_resume(request.user, resume):
        return HttpResponseForbidden("You do not have permission to view this resume.")

    _ensure_builtin_templates()

    if request.method == "POST":
        tpl_id = request.POST.get("template_id")
        if tpl_id:
            tpl = ResumeTemplate.objects.filter(pk=tpl_id, is_active=True).first()
            if tpl:
                resume.template = tpl
                if resume.generated_pdf:
                    try:
                        resume.generated_pdf.delete(save=False)
                    except Exception:
                        pass
                    resume.generated_pdf = None
                resume.save(update_fields=["template", "generated_pdf", "updated_at"])
                messages.success(request, f"Template changed to {tpl.name}.")
        return redirect("resumes:resume_preview", pk=resume.pk)

    style = _template_style(resume, request)
    return render(request, "resumes/resume_preview.html", {
        "resume": resume,
        "template_style": style,
        "style_label": _style_label(style),
        "templates_list": ResumeTemplate.objects.filter(is_active=True),
        "personal": _resume_personal(resume),
        "document_url": reverse("resumes:resume_document", args=[resume.pk]),
    })


@login_required
@xframe_options_sameorigin
def resume_document(request, pk):
    resume = get_object_or_404(
        Resume.objects.select_related("student", "student__user", "template"),
        pk=pk,
    )
    if not _can_access_resume(request.user, resume):
        return HttpResponseForbidden("You do not have permission to view this resume.")
    style = _template_style(resume, request)
    html = render_resume_html(resume, style)
    response = HttpResponse(html, content_type="text/html; charset=utf-8")
    response["Cache-Control"] = "no-store"
    return response


@login_required
@require_POST
def resume_live_preview(request):
    """Render the *same* document used by the PDF for live, unsaved edits."""
    student = _preview_student(request)
    if student is None:
        return HttpResponseForbidden("A student profile is required to preview a resume.")
    style_key = _style_from_post(request.POST)
    context = context_from_post(student, request.POST, style_key)
    html = render_document(context)
    response = HttpResponse(html, content_type="text/html; charset=utf-8")
    response["Cache-Control"] = "no-store"
    return response


@login_required
def resume_download_pdf(request, pk):
    resume = get_object_or_404(
        Resume.objects.select_related("student", "student__user", "template"), pk=pk
    )
    if not _can_access_resume(request.user, resume):
        return HttpResponseForbidden("You do not have permission to download this resume.")

    context = context_from_resume(resume)
    html = render_document(context)
    pdf_bytes = html_to_pdf(html, context)
    if not pdf_bytes:
        messages.error(
            request,
            "PDF generation is temporarily unavailable. Please try again, or contact the placement cell.",
        )
        return redirect("resumes:resume_preview", pk=pk)

    filename = _safe_filename(
        f"{_resume_personal(resume).get('name') or resume.student}_resume_v{resume.version}.pdf"
    )
    try:
        if resume.generated_pdf:
            resume.generated_pdf.delete(save=False)
        resume.generated_pdf.save(filename, ContentFile(pdf_bytes), save=True)
        _create_version_snapshot(resume)
    except Exception:
        # Return the generated bytes even if the cache write fails.
        pass

    response = HttpResponse(pdf_bytes, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    response["Cache-Control"] = "no-store"
    return response


def _safe_filename(name):
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", str(name)).strip("_")
    return name or "resume.pdf"


@login_required
@require_POST
def resume_duplicate(request, pk):
    resume = get_object_or_404(Resume.objects.select_related("student"), pk=pk)
    if not _can_access_resume(request.user, resume):
        return HttpResponseForbidden("You do not have permission to duplicate this resume.")

    base_title = f"{resume.title} (Copy)"
    title = base_title[:300]
    suffix = 2
    while Resume.objects.filter(student=resume.student, title=title).exists():
        title = f"{base_title} {suffix}"[:300]
        suffix += 1

    duplicate = Resume(
        student=resume.student,
        title=title,
        template=resume.template,
        personal_data=copy.deepcopy(resume.personal_data),
        objective=resume.objective,
        education_data=copy.deepcopy(resume.education_data),
        experience_data=copy.deepcopy(resume.experience_data),
        skills_data=copy.deepcopy(resume.skills_data),
        projects_data=copy.deepcopy(resume.projects_data),
        certifications_data=copy.deepcopy(resume.certifications_data),
        languages_data=copy.deepcopy(resume.languages_data),
        achievements=resume.achievements,
        activities=resume.activities,
        declaration=resume.declaration,
        section_order=copy.deepcopy(resume.section_order),
        hidden_sections=copy.deepcopy(resume.hidden_sections),
        version=1,
        is_primary=False,
        is_approved=False,
    )
    duplicate.save()
    _create_version_snapshot(duplicate)
    messages.success(request, f"Created “{duplicate.title}”. You can now tailor it for another role.")
    return redirect("resumes:resume_edit", pk=duplicate.pk)


@login_required
@require_POST
def resume_rename(request, pk):
    resume = get_object_or_404(Resume, pk=pk)
    if not _can_access_resume(request.user, resume):
        return HttpResponseForbidden("You do not have permission to rename this resume.")

    title = (request.POST.get("title") or "").strip()
    if not title:
        messages.error(request, "Resume name cannot be empty.")
    elif len(title) > 300:
        messages.error(request, "Resume name must be 300 characters or fewer.")
    elif Resume.objects.filter(student=resume.student, title=title).exclude(pk=resume.pk).exists():
        messages.error(request, "You already have a resume with that name.")
    else:
        resume.title = title
        resume.save(update_fields=["title", "updated_at"])
        messages.success(request, "Resume renamed successfully.")
    return redirect("resumes:resume_list")


@login_required
@require_POST
def resume_delete(request, pk):
    resume = get_object_or_404(Resume.objects.select_related("student"), pk=pk)
    if not _can_access_resume(request.user, resume):
        return HttpResponseForbidden("You do not have permission to delete this resume.")

    student = resume.student
    was_primary = resume.is_primary
    title = resume.title
    resume.delete()
    if was_primary:
        replacement = Resume.objects.filter(student=student).order_by("-updated_at").first()
        if replacement:
            replacement.is_primary = True
            replacement.save(update_fields=["is_primary", "updated_at"])
    messages.success(request, f"Resume “{title}” deleted.")
    return redirect("resumes:resume_list")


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
    if not _can_access_resume(request.user, resume):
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
    _ensure_builtin_templates()
    templates = ResumeTemplate.objects.filter(is_active=True)
    if _is_staff(request.user) and request.GET.get("all"):
        templates = ResumeTemplate.objects.all()
    return render(request, "resumes/templates_list.html", {
        "templates": templates,
        "builtin_styles": ResumeTemplate.BUILTIN_STYLES,
    })


# ---------------------------------------------------------------------------
# ATS Score Calculation
# ---------------------------------------------------------------------------

@login_required
def calculate_ats_score(request, pk):
    resume = get_object_or_404(Resume, pk=pk)
    if not _can_access_resume(request.user, resume):
        return HttpResponseForbidden("You do not have permission.")

    score = _compute_ats_score(resume)
    resume.ats_score = score
    resume.save(update_fields=["ats_score", "updated_at"])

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

    edu = resume.education_list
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
    parts = [
        resume.objective or "",
        resume.achievements or "",
        resume.activities or "",
        resume.declaration or "",
    ]
    parts.extend([str(v) for v in _resume_personal(resume).values() if v])
    for field_name in [
        "education_data", "experience_data", "skills_data",
        "projects_data", "certifications_data", "languages_data",
    ]:
        data = getattr(resume, field_name, None)
        if isinstance(data, list):
            for item in data:
                if isinstance(item, dict):
                    parts.append(" ".join(str(v) for v in item.values() if v))
                else:
                    parts.append(str(item))
        elif isinstance(data, dict):
            parts.append(" ".join(str(v) for v in data.values() if v))
    return " ".join(parts)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _create_version_snapshot(resume):
    snapshot = {
        "title": resume.title,
        "personal_data": resume.personal_data,
        "objective": resume.objective,
        "education_data": resume.education_data,
        "experience_data": resume.experience_data,
        "skills_data": resume.skills_data,
        "projects_data": resume.projects_data,
        "certifications_data": resume.certifications_data,
        "languages_data": resume.languages_data,
        "achievements": resume.achievements,
        "activities": resume.activities,
        "declaration": resume.declaration,
        "section_order": resume.section_order,
        "hidden_sections": resume.hidden_sections,
        "template_id": resume.template_id,
    }
    ResumeVersion.objects.update_or_create(
        resume=resume,
        version_number=resume.version,
        defaults={
            "data_snapshot": snapshot,
            "pdf_file": resume.generated_pdf if resume.generated_pdf else None,
        },
    )
