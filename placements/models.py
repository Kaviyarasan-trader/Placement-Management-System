from django.conf import settings
from django.db import models


class PlacementDrive(models.Model):
    STATUS_CHOICES = [
        ('DRAFT', 'Draft'), ('REGISTRATION_OPEN', 'Registration Open'),
        ('REGISTRATION_CLOSED', 'Registration Closed'),
        ('IN_PROGRESS', 'In Progress'), ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]
    company = models.ForeignKey('companies.Company', on_delete=models.CASCADE, related_name='drives')
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    academic_year = models.ForeignKey('academics.AcademicYear', on_delete=models.SET_NULL, null=True)
    drive_date = models.DateField()
    registration_deadline = models.DateField(null=True, blank=True)
    package_min = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    package_max = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    bond_details = models.TextField(blank=True)
    job_role = models.CharField(max_length=200, blank=True)
    job_description = models.TextField(blank=True)
    experience_required = models.CharField(max_length=100, blank=True)
    skills_required = models.TextField(blank=True)
    departments = models.ManyToManyField('academics.Department', blank=True)
    eligible_years = models.CharField(max_length=50, default='3', help_text='Comma-separated year numbers')
    min_10th_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text='Minimum 10th percentage for eligibility')
    min_11th_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text='Minimum 11th percentage for eligibility')
    min_12th_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True, help_text='Minimum 12th percentage for eligibility')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='DRAFT')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-drive_date']

    def __str__(self):
        return f"{self.title} - {self.company.name}"


class PlacementRegistration(models.Model):
    STATUS_CHOICES = [('REGISTERED', 'Registered'), ('CANCELLED', 'Cancelled')]
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='registrations')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='placement_registrations')
    registered_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='REGISTERED')
    cancellation_reason = models.TextField(blank=True)

    class Meta:
        unique_together = ['drive', 'student']

    def __str__(self):
        return f"{self.student} - {self.drive.title}"


class EligibleStudent(models.Model):
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='eligible_students')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE)
    is_eligible = models.BooleanField(default=True)
    eligibility_notes = models.TextField(blank=True)
    auto_generated = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['drive', 'student']

    def __str__(self):
        return f"{self.student} - Eligible: {self.is_eligible}"


class PlacementApplication(models.Model):
    STATUS_CHOICES = [
        ('APPLIED', 'Applied'), ('SHORTLISTED', 'Shortlisted'),
        ('REJECTED', 'Rejected'), ('WITHDRAWN', 'Withdrawn'),
    ]
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='applications')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='placement_applications')
    applied_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='APPLIED')
    notes = models.TextField(blank=True)

    class Meta:
        unique_together = ['drive', 'student']

    def __str__(self):
        return f"{self.student} - {self.drive.title}"


class PlacementResult(models.Model):
    RESULT_CHOICES = [
        ('PENDING', 'Pending'), ('SELECTED', 'Selected'),
        ('REJECTED', 'Rejected'), ('ON_HOLD', 'On Hold'),
    ]
    drive = models.ForeignKey(PlacementDrive, on_delete=models.CASCADE, related_name='results')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='placement_results')
    result = models.CharField(max_length=15, choices=RESULT_CHOICES, default='PENDING')
    package_offered = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    designation_offered = models.CharField(max_length=200, blank=True)
    offer_letter = models.FileField(upload_to='offer_letters/', blank=True)
    offer_date = models.DateField(null=True, blank=True)
    joining_date = models.DateField(null=True, blank=True)
    is_accepted = models.BooleanField(default=False)
    acceptance_deadline = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['drive', 'student']
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.student} - {self.drive.title} - {self.result}"
