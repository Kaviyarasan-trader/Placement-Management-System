from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


class Student(models.Model):
    GENDER_CHOICES = [
        ("M", "Male"),
        ("F", "Female"),
        ("O", "Other"),
    ]

    BLOOD_GROUP_CHOICES = [
        ("A+", "A+"),
        ("A-", "A-"),
        ("B+", "B+"),
        ("B-", "B-"),
        ("O+", "O+"),
        ("O-", "O-"),
        ("AB+", "AB+"),
        ("AB-", "AB-"),
    ]

    COMMUNITY_CHOICES = [
        ("SC", "SC"),
        ("ST", "ST"),
        ("BC", "BC"),
        ("MBC", "MBC"),
        ("OC", "OC"),
        ("Other", "Other"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    register_number = models.CharField(max_length=20, unique=True)
    roll_number = models.CharField(max_length=15, blank=True)
    department = models.ForeignKey(
        "academics.Department",
        on_delete=models.SET_NULL,
        null=True,
        related_name="students",
    )
    course = models.ForeignKey(
        "academics.Course",
        on_delete=models.SET_NULL,
        null=True,
        related_name="students",
    )
    year = models.ForeignKey(
        "academics.Year",
        on_delete=models.SET_NULL,
        null=True,
        related_name="students",
    )
    section = models.ForeignKey(
        "academics.Section",
        on_delete=models.SET_NULL,
        null=True,
        related_name="students",
    )
    admission_date = models.DateField(null=True, blank=True)
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDER_CHOICES, blank=True)
    blood_group = models.CharField(max_length=3, choices=BLOOD_GROUP_CHOICES, blank=True)
    community = models.CharField(max_length=10, choices=COMMUNITY_CHOICES, blank=True)
    address_line1 = models.CharField(max_length=255, blank=True)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100, blank=True)
    state = models.CharField(max_length=100, blank=True)
    pincode = models.CharField(max_length=10, blank=True)
    phone = models.CharField(max_length=15, blank=True)
    alternate_phone = models.CharField(max_length=15, blank=True)
    email = models.EmailField(blank=True)
    profile_photo = models.ImageField(upload_to="students/profile_photos/", blank=True)
    signature = models.ImageField(upload_to="students/signatures/", blank=True)
    is_active = models.BooleanField(default=True)
    is_placement_eligible = models.BooleanField(default=True)

    sslc_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    sslc_year_of_passing = models.PositiveIntegerField(null=True, blank=True)
    sslc_board = models.CharField(max_length=100, blank=True)
    hsc_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    hsc_year_of_passing = models.PositiveIntegerField(null=True, blank=True)
    hsc_board = models.CharField(max_length=100, blank=True)
    diploma_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    diploma_year_of_passing = models.PositiveIntegerField(null=True, blank=True)
    ug_cgpa = models.DecimalField(max_digits=4, decimal_places=2, null=True, blank=True)
    ug_year_of_passing = models.PositiveIntegerField(null=True, blank=True)
    arrear_status = models.CharField(max_length=30, blank=True)
    arrear_count = models.PositiveIntegerField(default=0)
    pan_number = models.CharField(max_length=10, blank=True)
    placement_willing = models.BooleanField(default=True)
    placement_reason = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_deleted = models.BooleanField(default=False)

    class Meta:
        ordering = ["register_number"]
        indexes = [
            models.Index(fields=["register_number"], name="idx_student_reg"),
            models.Index(fields=["department", "year", "section"], name="idx_student_dept_yr_sec"),
            models.Index(fields=["is_active", "is_placement_eligible"], name="idx_student_active_pl"),
            models.Index(fields=["is_deleted"], name="idx_student_soft_del"),
        ]

    def __str__(self):
        return f"{self.register_number} - {self.user.get_full_name()}"

    @property
    def full_name(self):
        return self.user.get_full_name()

    @property
    def current_year(self):
        return self.year.year_number if self.year else None

    @property
    def cgpa(self):
        latest = self.semester_marks.order_by("-semester__semester_number").first()
        return latest.cgpa if latest else None

    @property
    def sgpa(self):
        latest = self.semester_marks.order_by("-semester__semester_number").first()
        return latest.sgpa if latest else None

    @property
    def status(self):
        if self.is_deleted:
            return "deleted"
        if not self.is_active:
            return "inactive"
        ph = self.placement_histories.filter(status="PLACED").first()
        if ph:
            return "placed"
        return "active"

    @property
    def get_status_display(self):
        return self.status.title()

    @property
    def placement(self):
        return self.placement_histories.filter(status="PLACED").first()

    @property
    def has_arrears(self):
        latest = self.arrear_histories.order_by("-semester__semester_number").first()
        return latest.standing_arrears > 0 if latest else False

    def soft_delete(self):
        self.is_deleted = True
        self.is_active = False
        self.save(update_fields=["is_deleted", "is_active", "updated_at"])

    def restore(self):
        self.is_deleted = False
        self.is_active = True
        self.save(update_fields=["is_deleted", "is_active", "updated_at"])


class SemesterMarks(models.Model):
    RESULT_CHOICES = [
        ("PASS", "Pass"),
        ("FAIL", "Fail"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="semester_marks",
    )
    semester = models.ForeignKey(
        "academics.Semester",
        on_delete=models.PROTECT,
        related_name="marks",
    )
    subjects_data = models.JSONField(
        default=dict,
        help_text='JSON: {"subject_code": {"name": "...", "marks": 85, "max_marks": 100, "grade": "A"}}',
    )
    total_marks = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    max_marks = models.DecimalField(max_digits=7, decimal_places=2, default=0)
    percentage = models.DecimalField(
        max_digits=5, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    cgpa = models.DecimalField(
        max_digits=4, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    sgpa = models.DecimalField(
        max_digits=4, decimal_places=2, default=0,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    result = models.CharField(max_length=4, choices=RESULT_CHOICES, default="PASS")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["semester__semester_number"]
        unique_together = ["student", "semester"]
        indexes = [
            models.Index(fields=["student", "semester"], name="idx_sm_student_sem"),
            models.Index(fields=["result"], name="idx_sm_result"),
        ]

    def __str__(self):
        return f"{self.student.register_number} - Sem {self.semester} - {self.result}"

    def calculate_fields(self):
        if not self.subjects_data:
            return
        self.total_marks = sum(
            float(v.get("marks", 0)) for v in self.subjects_data.values()
        )
        self.max_marks = sum(
            float(v.get("max_marks", 100)) for v in self.subjects_data.values()
        )
        if self.max_marks > 0:
            self.percentage = round((self.total_marks / self.max_marks) * 100, 2)
        has_fail = any(
            float(v.get("marks", 0)) < (float(v.get("max_marks", 100)) * 0.4)
            for v in self.subjects_data.values()
        )
        self.result = "FAIL" if has_fail else "PASS"

    def save(self, *args, **kwargs):
        self.calculate_fields()
        super().save(*args, **kwargs)


class StudentSkill(models.Model):
    PROFICIENCY_CHOICES = [
        ("BEGINNER", "Beginner"),
        ("INTERMEDIATE", "Intermediate"),
        ("ADVANCED", "Advanced"),
        ("EXPERT", "Expert"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="skills",
    )
    skill_name = models.CharField(max_length=100)
    proficiency = models.CharField(max_length=15, choices=PROFICIENCY_CHOICES)
    years_of_experience = models.DecimalField(
        max_digits=4, decimal_places=1, default=0,
        validators=[MinValueValidator(0)],
    )
    certified = models.BooleanField(default=False)
    certificate_file = models.FileField(
        upload_to="students/skill_certificates/", blank=True,
    )

    class Meta:
        ordering = ["skill_name"]
        unique_together = ["student", "skill_name"]
        indexes = [
            models.Index(fields=["skill_name"], name="idx_ss_skill"),
            models.Index(fields=["proficiency"], name="idx_ss_prof"),
        ]

    def __str__(self):
        return f"{self.student.register_number} - {self.skill_name} ({self.proficiency})"


class StudentProject(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="projects",
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    technologies = models.CharField(
        max_length=500, blank=True,
        help_text="Comma-separated technologies used",
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    guide_name = models.CharField(max_length=200, blank=True)
    is_ongoing = models.BooleanField(default=False)
    github_url = models.URLField(blank=True)
    live_url = models.URLField(blank=True)

    class Meta:
        ordering = ["-start_date"]
        indexes = [
            models.Index(fields=["student"], name="idx_sp_student"),
            models.Index(fields=["is_ongoing"], name="idx_sp_ongoing"),
        ]

    def __str__(self):
        return f"{self.student.register_number} - {self.title}"


class StudentCertification(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="certifications",
    )
    name = models.CharField(max_length=255)
    issuing_organization = models.CharField(max_length=255)
    issue_date = models.DateField()
    expiry_date = models.DateField(null=True, blank=True)
    credential_id = models.CharField(max_length=200, blank=True)
    credential_url = models.URLField(blank=True)
    certificate_file = models.FileField(
        upload_to="students/certificates/", blank=True,
    )

    class Meta:
        ordering = ["-issue_date"]
        indexes = [
            models.Index(fields=["student"], name="idx_sc_student"),
            models.Index(fields=["issuing_organization"], name="idx_sc_org"),
        ]

    def __str__(self):
        return f"{self.student.register_number} - {self.name}"


class StudentLanguage(models.Model):
    PROFICIENCY_CHOICES = [
        ("READ", "Read"),
        ("WRITE", "Write"),
        ("SPEAK", "Speak"),
        ("FLUENT", "Fluent"),
        ("NATIVE", "Native"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="languages",
    )
    language = models.CharField(max_length=100)
    proficiency = models.CharField(max_length=10, choices=PROFICIENCY_CHOICES)

    class Meta:
        ordering = ["language"]
        unique_together = ["student", "language"]
        indexes = [
            models.Index(fields=["language"], name="idx_slang_lang"),
        ]

    def __str__(self):
        return f"{self.student.register_number} - {self.language} ({self.proficiency})"


class StudentPlacementHistory(models.Model):
    STATUS_CHOICES = [
        ("PLACED", "Placed"),
        ("NOT_PLACED", "Not Placed"),
    ]

    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="placement_histories",
    )
    company_name = models.CharField(max_length=255)
    designation = models.CharField(max_length=200)
    package_lpa = models.DecimalField(
        max_digits=8, decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    year_of_joining = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="PLACED")

    class Meta:
        ordering = ["-year_of_joining"]
        indexes = [
            models.Index(fields=["student"], name="idx_sph_student"),
            models.Index(fields=["status"], name="idx_sph_status"),
            models.Index(fields=["company_name"], name="idx_sph_company"),
        ]

    def __str__(self):
        return f"{self.student.register_number} - {self.company_name} ({self.status})"


class StudentArrearHistory(models.Model):
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name="arrear_histories",
    )
    semester = models.ForeignKey(
        "academics.Semester",
        on_delete=models.PROTECT,
        related_name="arrear_histories",
    )
    arrear_count = models.PositiveIntegerField(default=0)
    cleared_count = models.PositiveIntegerField(default=0)
    standing_arrears = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["semester__semester_number"]
        unique_together = ["student", "semester"]
        indexes = [
            models.Index(fields=["student", "semester"], name="idx_sah_student_sem"),
            models.Index(fields=["standing_arrears"], name="idx_sah_arrears"),
        ]

    def __str__(self):
        return (
            f"{self.student.register_number} - Sem {self.semester} "
            f"- Arrears: {self.standing_arrears}"
        )

    def save(self, *args, **kwargs):
        self.standing_arrears = self.arrear_count - self.cleared_count
        super().save(*args, **kwargs)
