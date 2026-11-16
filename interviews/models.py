from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class InterviewRound(models.Model):
    ROUND_TYPE_CHOICES = [
        ("APTITUDE", "Aptitude"),
        ("CODING", "Coding"),
        ("TECHNICAL", "Technical"),
        ("HR", "HR"),
        ("FINAL_HR", "Final HR"),
        ("GROUP_DISCUSSION", "Group Discussion"),
    ]

    drive = models.ForeignKey(
        "placements.PlacementDrive",
        on_delete=models.CASCADE,
        related_name="interview_rounds",
    )
    name = models.CharField(max_length=200)
    round_type = models.CharField(max_length=20, choices=ROUND_TYPE_CHOICES)
    description = models.TextField(blank=True, default="")
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    venue = models.CharField(max_length=300, blank=True, default="")
    interviewer_name = models.CharField(max_length=200, blank=True, default="")
    interviewer_designation = models.CharField(max_length=200, blank=True, default="")
    max_marks = models.PositiveIntegerField(default=100)
    passing_marks = models.PositiveIntegerField(default=40)
    instructions = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["date", "start_time"]
        unique_together = ["drive", "name"]

    def __str__(self):
        return f"{self.drive} - {self.name} ({self.get_round_type_display()})"


class InterviewResult(models.Model):
    STATUS_CHOICES = [
        ("PENDING", "Pending"),
        ("SELECTED", "Selected"),
        ("REJECTED", "Rejected"),
        ("NOT_APPEARED", "Not Appeared"),
    ]

    round = models.ForeignKey(
        InterviewRound,
        on_delete=models.CASCADE,
        related_name="results",
    )
    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="interview_results",
    )
    marks_obtained = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="PENDING")
    remarks = models.TextField(blank=True, default="")
    interviewer_feedback = models.TextField(blank=True, default="")
    time_taken = models.DurationField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ["round", "student"]

    def __str__(self):
        return f"{self.student} - {self.round} ({self.get_status_display()})"

    @property
    def is_pass(self):
        if self.marks_obtained is not None:
            return self.marks_obtained >= self.round.passing_marks
        return False


class InterviewSchedule(models.Model):
    STATUS_CHOICES = [
        ("SCHEDULED", "Scheduled"),
        ("CONFIRMED", "Confirmed"),
        ("COMPLETED", "Completed"),
        ("CANCELLED", "Cancelled"),
        ("NO_SHOW", "No Show"),
    ]

    drive = models.ForeignKey(
        "placements.PlacementDrive",
        on_delete=models.CASCADE,
        related_name="interview_schedules",
    )
    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="interview_schedules",
    )
    round = models.ForeignKey(
        InterviewRound,
        on_delete=models.CASCADE,
        related_name="schedules",
    )
    scheduled_date = models.DateField()
    scheduled_time = models.TimeField()
    venue = models.CharField(max_length=300, blank=True, default="")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="SCHEDULED")
    notification_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["scheduled_date", "scheduled_time"]

    def __str__(self):
        return f"{self.student} - {self.round} on {self.scheduled_date}"


class MockInterview(models.Model):
    INTERVIEW_TYPE_CHOICES = [
        ("TECHNICAL", "Technical"),
        ("HR", "HR"),
        ("MOCK", "Mock"),
    ]

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="mock_interviews",
    )
    title = models.CharField(max_length=300)
    interview_type = models.CharField(max_length=20, choices=INTERVIEW_TYPE_CHOICES)
    conducted_by = models.CharField(max_length=200)
    date = models.DateField()
    duration_minutes = models.PositiveIntegerField(default=30)
    score = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    feedback = models.TextField(blank=True, default="")
    strengths = models.TextField(blank=True, default="")
    areas_to_improve = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date"]

    def __str__(self):
        return f"{self.student} - {self.title} ({self.get_interview_type_display()})"
