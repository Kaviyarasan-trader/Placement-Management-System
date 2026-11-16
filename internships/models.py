from django.conf import settings
from django.db import models


class Internship(models.Model):
    STATUS_CHOICES = [
        ('OPEN', 'Open'), ('CLOSED', 'Closed'),
        ('ONGOING', 'Ongoing'), ('COMPLETED', 'Completed'),
    ]
    MODE_CHOICES = [
        ('OFFICE', 'Office'), ('REMOTE', 'Remote'), ('HYBRID', 'Hybrid'),
    ]
    company = models.ForeignKey('companies.Company', on_delete=models.CASCADE, related_name='internships')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    department = models.ForeignKey('academics.Department', on_delete=models.SET_NULL, null=True, blank=True)
    start_date = models.DateField()
    end_date = models.DateField()
    stipend = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    location = models.CharField(max_length=200, blank=True)
    mode = models.CharField(max_length=10, choices=MODE_CHOICES, default='OFFICE')
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='OPEN')
    max_positions = models.PositiveIntegerField(default=1)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.company.name}"

    class Meta:
        ordering = ['-created_at']


class InternshipApplication(models.Model):
    STATUS_CHOICES = [
        ('APPLIED', 'Applied'), ('SHORTLISTED', 'Shortlisted'),
        ('INTERVIEW', 'Interview'), ('SELECTED', 'Selected'),
        ('REJECTED', 'Rejected'), ('WITHDRAWN', 'Withdrawn'),
    ]
    internship = models.ForeignKey(Internship, on_delete=models.CASCADE, related_name='applications')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='internship_applications')
    applied_at = models.DateTimeField(auto_now_add=True)
    resume = models.FileField(upload_to='internship_resumes/', blank=True)
    cover_letter = models.TextField(blank=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='APPLIED')
    remarks = models.TextField(blank=True)

    class Meta:
        unique_together = ['internship', 'student']

    def __str__(self):
        return f"{self.student} - {self.internship.title}"


class InternshipEnrollment(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'), ('ACTIVE', 'Active'),
        ('COMPLETED', 'Completed'), ('TERMINATED', 'Terminated'),
    ]
    application = models.OneToOneField(InternshipApplication, on_delete=models.CASCADE, related_name='enrollment')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='internship_enrollments')
    start_date = models.DateField()
    end_date = models.DateField()
    mentor_name = models.CharField(max_length=200, blank=True)
    mentor_email = models.EmailField(blank=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PENDING')
    completion_report = models.FileField(upload_to='internship_reports/', blank=True)
    completion_certificate = models.FileField(upload_to='internship_certificates/', blank=True)
    performance_rating = models.PositiveIntegerField(null=True, blank=True)
    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.student} - {self.application.internship.title}"


class InternshipAttendance(models.Model):
    enrollment = models.ForeignKey(InternshipEnrollment, on_delete=models.CASCADE, related_name='attendances')
    date = models.DateField()
    check_in_time = models.TimeField(null=True, blank=True)
    check_out_time = models.TimeField(null=True, blank=True)
    is_present = models.BooleanField(default=True)
    work_summary = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['enrollment', 'date']
        ordering = ['-date']
