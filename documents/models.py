import os
from django.db import models
from django.conf import settings


def document_upload_path(instance, filename):
    return f'documents/{instance.category}/{filename}'


class DocumentCategory(models.Model):
    name = models.CharField(max_length=200, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Document Category'
        verbose_name_plural = 'Document Categories'

    def __str__(self):
        return self.name


class Document(models.Model):
    title = models.CharField(max_length=255)
    category = models.ForeignKey(
        DocumentCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents'
    )
    file = models.FileField(upload_to=document_upload_path)
    file_type = models.CharField(max_length=50, blank=True, editable=False)
    file_size = models.PositiveBigIntegerField(default=0, editable=False)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='uploaded_documents'
    )
    department = models.ForeignKey(
        'academics.Department',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents'
    )
    is_public = models.BooleanField(
        default=False,
        help_text='Public documents can be viewed by all users'
    )
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(
        default=False,
        help_text='Soft delete flag'
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Document'
        verbose_name_plural = 'Documents'
        indexes = [
            models.Index(fields=['category']),
            models.Index(fields=['uploaded_by']),
            models.Index(fields=['-created_at']),
            models.Index(fields=['is_deleted']),
        ]

    def __str__(self):
        return self.title

    def save(self, *args, **kwargs):
        if self.file:
            ext = os.path.splitext(self.file.name)[1].lower()
            file_type_map = {
                '.pdf': 'PDF',
                '.doc': 'Word Document',
                '.docx': 'Word Document',
                '.xls': 'Excel Spreadsheet',
                '.xlsx': 'Excel Spreadsheet',
                '.ppt': 'PowerPoint Presentation',
                '.pptx': 'PowerPoint Presentation',
                '.txt': 'Text File',
                '.csv': 'CSV File',
                '.jpg': 'JPEG Image',
                '.jpeg': 'JPEG Image',
                '.png': 'PNG Image',
                '.gif': 'GIF Image',
                '.zip': 'ZIP Archive',
                '.rar': 'RAR Archive',
            }
            self.file_type = file_type_map.get(ext, ext.upper().replace('.', ''))
            if self.file.size:
                self.file_size = self.file.size
        super().save(*args, **kwargs)

    def soft_delete(self):
        self.is_deleted = True
        self.save(update_fields=['is_deleted'])

    def restore(self):
        self.is_deleted = False
        self.save(update_fields=['is_deleted'])

    @property
    def file_extension(self):
        return os.path.splitext(self.file.name)[1].lower() if self.file else ''

    @property
    def formatted_file_size(self):
        size = self.file_size
        if size < 1024:
            return f"{size} B"
        elif size < 1024 * 1024:
            return f"{size / 1024:.1f} KB"
        elif size < 1024 * 1024 * 1024:
            return f"{size / (1024 * 1024):.1f} MB"
        else:
            return f"{size / (1024 * 1024 * 1024):.1f} GB"

    def user_has_access(self, user):
        if self.is_public:
            return True
        if self.uploaded_by == user:
            return True
        if getattr(user, 'is_demo', False):
            # Demo accounts may only read documents they uploaded themselves
            # or documents uploaded by other demo accounts.
            return bool(getattr(self.uploaded_by, 'is_demo', False))
        if user.is_staff or user.is_superuser:
            return True
        if hasattr(user, 'role') and user.role in ['HOD', 'PLACEMENT_OFFICER', 'SUPER_ADMIN']:
            return True
        return DocumentAccess.objects.filter(
            document=self, user=user
        ).exists()


class DocumentAccess(models.Model):
    ACCESS_LEVEL_CHOICES = [
        ('VIEW', 'View'),
        ('DOWNLOAD', 'Download'),
        ('EDIT', 'Edit'),
    ]

    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='access_entries'
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='document_accesses'
    )
    access_level = models.CharField(
        max_length=10,
        choices=ACCESS_LEVEL_CHOICES,
        default='VIEW'
    )
    granted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='granted_document_accesses'
    )
    granted_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-granted_at']
        unique_together = ['document', 'user']
        verbose_name = 'Document Access'
        verbose_name_plural = 'Document Accesses'

    def __str__(self):
        return f"{self.user.email} - {self.document.title} ({self.access_level})"

    @property
    def is_expired(self):
        if self.expires_at:
            from django.utils import timezone
            return timezone.now() > self.expires_at
        return False

    def is_valid(self):
        return not self.is_expired
