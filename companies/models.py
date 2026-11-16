from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Company(models.Model):
    INDUSTRY_CHOICES = [
        ('IT', 'IT'), ('ITES', 'ITeS'), ('BANKING', 'Banking'),
        ('MANUFACTURING', 'Manufacturing'), ('CONSULTING', 'Consulting'),
        ('OTHER', 'Other'),
    ]
    COMPANY_TYPE_CHOICES = [
        ('PRODUCT', 'Product'), ('SERVICE', 'Service'),
        ('MIXED', 'Mixed'), ('GOVT', 'Govt'), ('STARTUP', 'Startup'),
    ]
    name = models.CharField(max_length=255)
    slug = models.SlugField(unique=True, blank=True)
    logo = models.ImageField(upload_to='company_logos/', blank=True)
    website = models.URLField(blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=15, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    industry = models.CharField(max_length=20, choices=INDUSTRY_CHOICES, default='IT')
    company_type = models.CharField(max_length=15, choices=COMPANY_TYPE_CHOICES, default='SERVICE')
    description = models.TextField(blank=True)
    established_year = models.PositiveIntegerField(null=True, blank=True)
    employee_count = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class CompanyHR(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='hrs')
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
        null=True, blank=True, related_name='company_hr_profile'
    )
    name = models.CharField(max_length=200)
    designation = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=15)
    email = models.EmailField()
    is_primary = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.company.name}"


class CompanyDocument(models.Model):
    DOC_TYPE_CHOICES = [
        ('PROFILE', 'Company Profile'), ('JD', 'Job Description'),
        ('OFFER', 'Offer Letter'), ('LETTER', 'Appointment Letter'),
        ('CONTRACT', 'Contract'), ('OTHER', 'Other'),
    ]
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='documents')
    title = models.CharField(max_length=255)
    document_type = models.CharField(max_length=15, choices=DOC_TYPE_CHOICES, default='OTHER')
    file = models.FileField(upload_to='company_documents/')
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} - {self.company.name}"


class CompanyVisit(models.Model):
    PURPOSE_CHOICES = [
        ('PLACEMENT', 'Placement'), ('INTERNSHIP', 'Internship'),
        ('TRAINING', 'Training'), ('OTHER', 'Other'),
    ]
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='visits')
    academic_year = models.ForeignKey(
        'academics.AcademicYear', on_delete=models.SET_NULL, null=True
    )
    visit_date = models.DateField()
    purpose = models.CharField(max_length=15, choices=PURPOSE_CHOICES, default='PLACEMENT')
    description = models.TextField(blank=True)
    visited_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    feedback = models.TextField(blank=True)
    rating = models.PositiveIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-visit_date']

    def __str__(self):
        return f"{self.company.name} - {self.visit_date}"


class CompanyFeedback(models.Model):
    TYPE_CHOICES = [('STUDENT', 'Student'), ('COMPANY', 'Company')]
    company_visit = models.ForeignKey(CompanyVisit, on_delete=models.CASCADE, related_name='feedbacks')
    student = models.ForeignKey(
        'students.Student', on_delete=models.CASCADE, null=True, blank=True
    )
    feedback_type = models.CharField(max_length=10, choices=TYPE_CHOICES)
    rating = models.PositiveIntegerField(default=5)
    comments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
