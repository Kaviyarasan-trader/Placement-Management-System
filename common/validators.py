"""Reusable, defence-in-depth validators for user supplied uploads."""

from pathlib import Path

from django.core.exceptions import ValidationError

MAX_DOCUMENT_SIZE = 50 * 1024 * 1024  # 50 MB
MAX_RESUME_SIZE = 10 * 1024 * 1024  # 10 MB
MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MB
MAX_CSV_SIZE = 20 * 1024 * 1024  # 20 MB
MAX_TRAINING_MATERIAL_SIZE = 100 * 1024 * 1024  # 100 MB

DOCUMENT_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
    ".txt", ".csv", ".jpg", ".jpeg", ".png", ".gif", ".webp", ".zip",
}
RESUME_EXTENSIONS = {".pdf", ".doc", ".docx"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
CSV_IMPORT_EXTENSIONS = {".csv", ".xlsx", ".xls"}
TRAINING_EXTENSIONS = DOCUMENT_EXTENSIONS | {".mp4", ".webm", ".mp3"}


def _extension(filename):
    return Path(filename or "").suffix.lower()


def validate_uploaded_file(
    uploaded_file,
    *,
    allowed_extensions,
    max_size,
    label="File",
    allowed_label=None,
):
    """Validate extension and size of an uploaded file.

    ``allowed_label`` is a human friendly description such as "PDF or Word".
    """
    if not uploaded_file:
        return uploaded_file

    extension = _extension(getattr(uploaded_file, "name", ""))
    if extension not in allowed_extensions:
        allowed = allowed_label or ", ".join(
            sorted(ext.lstrip(".").upper() for ext in allowed_extensions)
        )
        raise ValidationError(
            f"{label}: unsupported file type '{extension or 'unknown'}'. "
            f"Allowed types: {allowed}."
        )

    size = getattr(uploaded_file, "size", 0) or 0
    if size > max_size:
        raise ValidationError(
            f"{label} must be smaller than {max_size // (1024 * 1024)} MB."
        )
    return uploaded_file


def validate_document_upload(uploaded_file):
    return validate_uploaded_file(
        uploaded_file,
        allowed_extensions=DOCUMENT_EXTENSIONS,
        max_size=MAX_DOCUMENT_SIZE,
        label="Document",
    )


def validate_resume_upload(uploaded_file):
    return validate_uploaded_file(
        uploaded_file,
        allowed_extensions=RESUME_EXTENSIONS,
        max_size=MAX_RESUME_SIZE,
        label="Resume",
        allowed_label="PDF, DOC or DOCX",
    )


def validate_image_upload(uploaded_file):
    return validate_uploaded_file(
        uploaded_file,
        allowed_extensions=IMAGE_EXTENSIONS,
        max_size=MAX_IMAGE_SIZE,
        label="Image",
        allowed_label="JPG, PNG, GIF or WEBP",
    )


def validate_csv_upload(uploaded_file):
    return validate_uploaded_file(
        uploaded_file,
        allowed_extensions=CSV_IMPORT_EXTENSIONS,
        max_size=MAX_CSV_SIZE,
        label="Import file",
        allowed_label="CSV, XLS or XLSX",
    )


def validate_training_material(uploaded_file):
    return validate_uploaded_file(
        uploaded_file,
        allowed_extensions=TRAINING_EXTENSIONS,
        max_size=MAX_TRAINING_MATERIAL_SIZE,
        label="Training material",
    )
