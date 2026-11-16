from django.conf import settings
from django.db import models


class AcademicYear(models.Model):
    year_name = models.CharField(max_length=20, unique=True)
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        return self.year_name

    def save(self, *args, **kwargs):
        if self.is_current:
            AcademicYear.objects.filter(is_current=True).exclude(pk=self.pk).update(is_current=False)
        super().save(*args, **kwargs)


class Department(models.Model):
    NAAC_GRADE_CHOICES = [
        ('', 'Select'),
        ('A++', 'A++'),
        ('A+', 'A+'),
        ('A', 'A'),
        ('B++', 'B++'),
        ('B+', 'B+'),
        ('B', 'B'),
        ('C', 'C'),
    ]

    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)
    hod = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='hod_departments'
    )
    description = models.TextField(blank=True)
    established_year = models.PositiveIntegerField(null=True, blank=True)
    hod_phone = models.CharField(max_length=15, blank=True)
    office_location = models.CharField(max_length=200, blank=True)
    intake_capacity = models.PositiveIntegerField(default=60)
    nba_accredited = models.BooleanField(default=False)
    naac_grade = models.CharField(max_length=5, choices=NAAC_GRADE_CHOICES, blank=True)
    website = models.URLField(max_length=200, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class Course(models.Model):
    COURSE_TYPE_CHOICES = [
        ('UG', 'UG'),
        ('PG', 'PG'),
        ('DIPLOMA', 'Diploma'),
    ]
    DEGREE_CHOICES = [
        ('BE', 'BE'),
        ('BTech', 'B.Tech'),
        ('ME', 'ME'),
        ('MTech', 'M.Tech'),
        ('BCA', 'BCA'),
        ('MCA', 'MCA'),
        ('MBA', 'MBA'),
        ('BSc', 'B.Sc'),
        ('MSc', 'M.Sc'),
        ('Diploma', 'Diploma'),
        ('PhD', 'PhD'),
    ]

    department = models.ForeignKey(Department, on_delete=models.CASCADE, related_name='courses')
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=20, unique=True)
    course_type = models.CharField(max_length=10, choices=COURSE_TYPE_CHOICES, default='UG')
    programme_type = models.CharField(max_length=20, choices=[('ug', 'UG'), ('pg', 'PG'), ('diploma', 'Diploma'), ('phd', 'PhD'), ('certification', 'Certification')], default='ug')
    degree = models.CharField(max_length=20, blank=True, default='')
    duration_years = models.PositiveIntegerField(default=4)
    total_semesters = models.PositiveIntegerField(default=8)
    total_credits = models.PositiveIntegerField(null=True, blank=True)
    intake = models.PositiveIntegerField(default=60)
    affiliated_university = models.CharField(max_length=200, blank=True)
    accreditation = models.CharField(max_length=100, blank=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['department', 'name']

    def __str__(self):
        return f"{self.name} ({self.code})"


class Year(models.Model):
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='years')
    year_number = models.PositiveIntegerField()
    name = models.CharField(max_length=50)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['course', 'year_number']
        unique_together = ['course', 'year_number']

    def __str__(self):
        return f"{self.course.code} - {self.name}"


class Section(models.Model):
    SHIFT_CHOICES = [
        ('morning', 'Morning'),
        ('afternoon', 'Afternoon'),
    ]

    year = models.ForeignKey(Year, on_delete=models.CASCADE, related_name='sections')
    name = models.CharField(max_length=10)
    class_advisor = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, related_name='advised_sections'
    )
    academic_year = models.CharField(max_length=20, blank=True)
    max_strength = models.PositiveIntegerField(default=60)
    room_number = models.CharField(max_length=20, blank=True)
    shift = models.CharField(max_length=10, choices=SHIFT_CHOICES, default='morning')
    is_lab_section = models.BooleanField(default=False)
    notes = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['year', 'name']
        unique_together = ['year', 'name']

    def __str__(self):
        return f"{self.year} - {self.name}"

    @property
    def current_count(self):
        return self.students.filter(is_active=True, is_deleted=False).count()


class Semester(models.Model):
    year = models.ForeignKey(Year, on_delete=models.CASCADE, related_name='semesters')
    semester_number = models.PositiveIntegerField()
    name = models.CharField(max_length=50)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ['year', 'semester_number']
        unique_together = ['year', 'semester_number']

    def __str__(self):
        return f"{self.year} - Sem {self.semester_number}"


class PlacementConfig(models.Model):
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.CASCADE, related_name='placement_configs')
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=6.0)
    max_standing_arrears = models.PositiveIntegerField(default=0)
    max_history_arrears = models.PositiveIntegerField(default=5)
    eligible_years = models.CharField(max_length=50, default='3', help_text='Comma-separated year numbers')
    departments_all = models.BooleanField(default=True)
    eligible_departments = models.ManyToManyField(Department, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Config for {self.academic_year.year_name}"
