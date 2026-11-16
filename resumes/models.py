import os

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class ResumeTemplate(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True, default="")
    template_file = models.FileField(upload_to="resume_templates/")
    preview_image = models.ImageField(upload_to="resume_template_previews/", blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def delete(self, *args, **kwargs):
        if self.template_file:
            if os.path.isfile(self.template_file.path):
                os.remove(self.template_file.path)
        if self.preview_image:
            if os.path.isfile(self.preview_image.path):
                os.remove(self.preview_image.path)
        super().delete(*args, **kwargs)


class Resume(models.Model):
    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="resumes",
    )
    title = models.CharField(max_length=300, default="My Resume")
    template = models.ForeignKey(
        ResumeTemplate,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resumes",
    )
    objective = models.TextField(blank=True, default="")
    education_data = models.JSONField(default=dict, blank=True)
    experience_data = models.JSONField(default=list, blank=True)
    skills_data = models.JSONField(default=list, blank=True)
    projects_data = models.JSONField(default=list, blank=True)
    certifications_data = models.JSONField(default=list, blank=True)
    languages_data = models.JSONField(default=list, blank=True)
    achievements = models.TextField(blank=True, default="")
    declaration = models.TextField(
        blank=True,
        default="I hereby declare that all the information furnished above is true to the best of my knowledge and belief.",
    )
    generated_pdf = models.FileField(upload_to="resumes/pdfs/", blank=True, null=True)
    ats_score = models.PositiveIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    is_approved = models.BooleanField(default=False)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_resumes",
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    version = models.PositiveIntegerField(default=1)
    is_primary = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_primary", "-updated_at"]
        unique_together = ["student", "title"]

    def __str__(self):
        return f"{self.student} - {self.title} (v{self.version})"

    @property
    def education_list(self):
        if isinstance(self.education_data, list):
            return self.education_data
        if isinstance(self.education_data, dict) and self.education_data:
            return [self.education_data]
        return []

    def save(self, *args, **kwargs):
        if self.is_primary:
            Resume.objects.filter(
                student=self.student, is_primary=True
            ).exclude(pk=self.pk).update(is_primary=False)
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        if self.generated_pdf:
            if os.path.isfile(self.generated_pdf.path):
                os.remove(self.generated_pdf.path)
        super().delete(*args, **kwargs)


class ResumeVersion(models.Model):
    resume = models.ForeignKey(
        Resume,
        on_delete=models.CASCADE,
        related_name="versions",
    )
    version_number = models.PositiveIntegerField()
    data_snapshot = models.JSONField(default=dict)
    pdf_file = models.FileField(upload_to="resumes/versions/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-version_number"]
        unique_together = ["resume", "version_number"]

    def __str__(self):
        return f"{self.resume.title} - Version {self.version_number}"

    def delete(self, *args, **kwargs):
        if self.pdf_file:
            if os.path.isfile(self.pdf_file.path):
                os.remove(self.pdf_file.path)
        super().delete(*args, **kwargs)
