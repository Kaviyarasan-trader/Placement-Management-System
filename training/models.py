from django.conf import settings
from django.db import models


class TrainingCategory(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    icon_class = models.CharField(max_length=50, blank=True, default='fas fa-graduation-cap')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        ordering = ['name']


class TrainingProgram(models.Model):
    STATUS_CHOICES = [
        ('PLANNED', 'Planned'), ('ONGOING', 'Ongoing'),
        ('COMPLETED', 'Completed'), ('CANCELLED', 'Cancelled'),
    ]
    title = models.CharField(max_length=255)
    category = models.ForeignKey(TrainingCategory, on_delete=models.CASCADE, related_name='programs')
    description = models.TextField(blank=True)
    trainer_name = models.CharField(max_length=200, blank=True)
    trainer_profile = models.TextField(blank=True)
    duration_hours = models.PositiveIntegerField(default=0)
    start_date = models.DateField()
    end_date = models.DateField()
    academic_year = models.ForeignKey('academics.AcademicYear', on_delete=models.SET_NULL, null=True)
    departments = models.ManyToManyField('academics.Department', blank=True)
    eligible_years = models.CharField(max_length=50, blank=True, default='1,2,3')
    max_participants = models.PositiveIntegerField(default=100)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='PLANNED')
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-start_date']


class TrainingSession(models.Model):
    program = models.ForeignKey(TrainingProgram, on_delete=models.CASCADE, related_name='sessions')
    session_number = models.PositiveIntegerField()
    title = models.CharField(max_length=255)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    topic = models.CharField(max_length=255, blank=True)
    materials_file = models.FileField(upload_to='training/materials/', blank=True)
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.program.title} - Session {self.session_number}"

    @property
    def duration_minutes(self):
        from datetime import datetime, date

        start = datetime.combine(date.today(), self.start_time)
        end = datetime.combine(date.today(), self.end_time)
        return max(int((end - start).total_seconds() // 60), 0)

    @property
    def present_count(self):
        return self.attendances.filter(is_present=True).count()

    @property
    def absent_count(self):
        return self.attendances.filter(is_present=False).count()

    class Meta:
        ordering = ['session_number']


class TrainingEnrollment(models.Model):
    STATUS_CHOICES = [
        ('ENROLLED', 'Enrolled'), ('COMPLETED', 'Completed'),
        ('DROPPED', 'Dropped'),
    ]
    program = models.ForeignKey(TrainingProgram, on_delete=models.CASCADE, related_name='enrollments')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE, related_name='training_enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='ENROLLED')
    completion_certificate = models.FileField(upload_to='training/certificates/', blank=True)
    overall_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return f"{self.student} - {self.program.title}"

    class Meta:
        unique_together = ['program', 'student']


class TrainingAttendance(models.Model):
    session = models.ForeignKey(TrainingSession, on_delete=models.CASCADE, related_name='attendances')
    student = models.ForeignKey('students.Student', on_delete=models.CASCADE)
    is_present = models.BooleanField(default=False)
    marks_scored = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    remarks = models.TextField(blank=True)
    marked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['session', 'student']


class TrainingEvaluation(models.Model):
    enrollment = models.ForeignKey(TrainingEnrollment, on_delete=models.CASCADE, related_name='evaluations')
    rating = models.PositiveIntegerField(default=5)
    feedback = models.TextField(blank=True)
    knowledge_gain = models.PositiveIntegerField(default=5)
    trainer_rating = models.PositiveIntegerField(default=5)
    created_at = models.DateTimeField(auto_now_add=True)
