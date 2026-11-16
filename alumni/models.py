from django.conf import settings
from django.db import models


class AlumniProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='alumni_profile')
    department = models.ForeignKey('academics.Department', on_delete=models.SET_NULL, null=True)
    course = models.ForeignKey('academics.Course', on_delete=models.SET_NULL, null=True, blank=True)
    passing_year = models.PositiveIntegerField()
    graduation_year = models.PositiveIntegerField(null=True, blank=True)
    current_company = models.CharField(max_length=255, blank=True)
    current_designation = models.CharField(max_length=200, blank=True)
    current_location = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    email = models.EmailField(blank=True)
    linkedin_url = models.URLField(blank=True)
    is_mentor = models.BooleanField(default=False)
    mentor_areas = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.get_full_name()} - {self.passing_year}"

    class Meta:
        ordering = ['-passing_year']


class AlumniEvent(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    event_date = models.DateField()
    venue = models.CharField(max_length=255, blank=True)
    organizer = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-event_date']

    def __str__(self):
        return self.title


class AlumniFeedback(models.Model):
    TYPE_CHOICES = [
        ('CAREER', 'Career Guidance'), ('PLACEMENT', 'Placement Feedback'),
        ('COLLEGE', 'College Experience'), ('OTHER', 'Other'),
    ]
    alumni = models.ForeignKey(AlumniProfile, on_delete=models.CASCADE, related_name='feedbacks')
    feedback_type = models.CharField(max_length=15, choices=TYPE_CHOICES, default='OTHER')
    rating = models.PositiveIntegerField(default=5)
    comments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
