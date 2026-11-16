"""Authentication-aware serving of uploaded media files.

Uploaded resumes, offer letters, certificates and student documents are private.
On PythonAnywhere, ``/media/`` must NOT be configured as a static mapping in the
Web tab - requests are routed to this view instead so every download is checked
against the logged-in user's role and ownership.
"""

import mimetypes
import os
from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, SuspiciousFileOperation
from django.http import FileResponse, Http404
from django.utils._os import safe_join
from django.views.decorators.http import require_safe

PRIVILEGED_ROLES = {"SUPER_ADMIN", "PRINCIPAL", "PLACEMENT_OFFICER"}


def _is_privileged(user):
    return bool(
        user.is_authenticated
        and (
            user.is_staff
            or user.is_superuser
            or getattr(user, "role", None) in PRIVILEGED_ROLES
        )
    )


def _can_view_student_record(user, student):
    if not user.is_authenticated:
        return False
    if _is_privileged(user):
        return True
    if student.user_id == user.id:
        return True

    role = getattr(user, "role", None)
    if role == "HOD":
        return bool(
            student.department_id
            and user.hod_departments.filter(pk=student.department_id).exists()
        )
    if role == "CLASS_ADVISOR":
        return bool(
            student.section_id
            and student.section.class_advisor_id == user.id
        )
    return False


def _hr_company_ids(user):
    if getattr(user, "role", None) != "COMPANY_HR":
        return set()
    from companies.models import CompanyHR

    return set(
        CompanyHR.objects.filter(user=user, is_active=True).values_list(
            "company_id", flat=True
        )
    )


def _check_access(user, path):
    """Return True when ``user`` may read the media file at ``path``."""
    from django.db.models import Q

    # Shared, non-personal assets.
    shared_prefixes = (
        "resume_templates/",
        "resume_template_previews/",
        "company_logos/",
        "training/materials/",
    )
    if path.startswith(shared_prefixes):
        return True

    from documents.models import Document

    document = Document.objects.filter(file=path, is_deleted=False).first()
    if document is not None:
        return document.user_has_access(user)

    from resumes.models import Resume, ResumeTemplate, ResumeVersion

    if ResumeTemplate.objects.filter(
        Q(template_file=path) | Q(preview_image=path)
    ).exists():
        return True

    if path.startswith("resumes/"):
        resume = Resume.objects.filter(generated_pdf=path).select_related(
            "student__user", "student__department", "student__section"
        ).first()
        if resume is None:
            version = ResumeVersion.objects.filter(pdf_file=path).select_related(
                "resume__student__user",
                "resume__student__department",
                "resume__student__section",
            ).first()
            resume = version.resume if version else None
        if resume is not None:
            return _can_view_student_record(user, resume.student)
        return _is_privileged(user)

    if path.startswith("students/"):
        from students.models import Student, StudentCertification, StudentSkill

        student = Student.objects.filter(
            Q(profile_photo=path) | Q(signature=path)
        ).select_related("user", "department", "section").first()
        if student is None:
            skill = StudentSkill.objects.filter(certificate_file=path).select_related(
                "student__user", "student__department", "student__section"
            ).first()
            student = skill.student if skill else None
        if student is None:
            certification = StudentCertification.objects.filter(
                certificate_file=path
            ).select_related(
                "student__user", "student__department", "student__section"
            ).first()
            student = certification.student if certification else None
        if student is not None:
            return _can_view_student_record(user, student)
        return _is_privileged(user)

    if path.startswith("internship_resumes/"):
        from internships.models import InternshipApplication

        application = InternshipApplication.objects.filter(
            resume=path
        ).select_related(
            "student__user", "student__department", "student__section",
            "internship",
        ).first()
        if application is None:
            return _is_privileged(user)
        if _can_view_student_record(user, application.student):
            return True
        return application.internship.company_id in _hr_company_ids(user)

    if path.startswith(("internship_reports/", "internship_certificates/")):
        from internships.models import InternshipEnrollment

        enrollment = InternshipEnrollment.objects.filter(
            Q(completion_report=path) | Q(completion_certificate=path)
        ).select_related(
            "student__user", "student__department", "student__section",
            "application__internship",
        ).first()
        if enrollment is None:
            return _is_privileged(user)
        if _can_view_student_record(user, enrollment.student):
            return True
        return enrollment.application.internship.company_id in _hr_company_ids(user)

    if path.startswith("offer_letters/"):
        from placements.models import PlacementResult

        result = PlacementResult.objects.filter(offer_letter=path).select_related(
            "student__user", "student__department", "student__section", "drive",
        ).first()
        if result is None:
            return _is_privileged(user)
        if _can_view_student_record(user, result.student):
            return True
        return result.drive.company_id in _hr_company_ids(user)

    if path.startswith("training/certificates/"):
        from training.models import TrainingEnrollment

        enrollment = TrainingEnrollment.objects.filter(
            completion_certificate=path
        ).select_related(
            "student__user", "student__department", "student__section"
        ).first()
        if enrollment is None:
            return _is_privileged(user)
        return _can_view_student_record(user, enrollment.student)

    if path.startswith("company_documents/"):
        from companies.models import CompanyDocument

        document = CompanyDocument.objects.filter(file=path).first()
        if document is None:
            return _is_privileged(user)
        return _is_privileged(user) or document.company_id in _hr_company_ids(user)

    if path.startswith("profile_photos/"):
        from accounts.models import User

        owner = User.objects.filter(profile_photo=path).first()
        if owner is None:
            return _is_privileged(user)
        return owner.pk == user.pk or _is_privileged(user)

    # Unknown upload directory: only administrators may read it.
    return _is_privileged(user)


@login_required
@require_safe
def protected_media(request, path):
    """Serve a media file after checking ownership/permissions."""
    try:
        full_path = safe_join(str(settings.MEDIA_ROOT), path)
    except (SuspiciousFileOperation, ValueError):
        raise Http404("Invalid media path.")

    if not os.path.isfile(full_path):
        raise Http404("Media file not found.")

    if not _check_access(request.user, path):
        raise PermissionDenied("You do not have permission to access this file.")

    content_type, _ = mimetypes.guess_type(full_path)
    as_attachment = request.GET.get("download") == "1"
    filename = Path(full_path).name.replace('"', "")

    response = FileResponse(
        open(full_path, "rb"),
        content_type=content_type or "application/octet-stream",
        as_attachment=as_attachment,
        filename=filename,
    )
    response["Cache-Control"] = "private, no-store"
    response["Pragma"] = "no-cache"
    return response
