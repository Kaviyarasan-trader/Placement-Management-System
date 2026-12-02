from django import forms

from common.validators import validate_csv_upload, validate_image_upload

from .models import (
    Student,
    SemesterMarks,
    StudentSkill,
    StudentProject,
    StudentCertification,
    StudentLanguage,
    StudentPlacementHistory,
    StudentArrearHistory,
)

BOOTSTRAP_ATTRS = {"class": "form-control"}
BOOTSTRAP_SELECT = {"class": "form-select"}
BOOTSTRAP_CHECKBOX = {"class": "form-check-input"}


class StudentForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = [
            "user",
            "register_number",
            "roll_number",
            "department",
            "course",
            "year",
            "section",
            "admission_date",
            "date_of_birth",
            "gender",
            "blood_group",
            "community",
            "address_line1",
            "address_line2",
            "city",
            "state",
            "pincode",
            "phone",
            "alternate_phone",
            "email",
            "profile_photo",
            "signature",
            "is_active",
            "is_placement_eligible",
            "sslc_percentage",
            "sslc_year_of_passing",
            "sslc_board",
            "hsc_percentage",
            "hsc_year_of_passing",
            "hsc_board",
            "diploma_percentage",
            "diploma_year_of_passing",
            "ug_cgpa",
            "ug_year_of_passing",
            "arrear_status",
            "arrear_count",
            "pan_number",
            "placement_willing",
            "placement_reason",
        ]
        widgets = {
            "user": forms.Select(attrs=BOOTSTRAP_SELECT),
            "register_number": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Register Number"}),
            "roll_number": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Roll Number"}),
            "department": forms.Select(attrs=BOOTSTRAP_SELECT),
            "course": forms.Select(attrs=BOOTSTRAP_SELECT),
            "year": forms.Select(attrs=BOOTSTRAP_SELECT),
            "section": forms.Select(attrs=BOOTSTRAP_SELECT),
            "admission_date": forms.DateInput(
                attrs={**BOOTSTRAP_ATTRS, "type": "date"},
                format="%Y-%m-%d",
            ),
            "date_of_birth": forms.DateInput(
                attrs={**BOOTSTRAP_ATTRS, "type": "date"},
                format="%Y-%m-%d",
            ),
            "gender": forms.Select(attrs=BOOTSTRAP_SELECT),
            "blood_group": forms.Select(attrs=BOOTSTRAP_SELECT),
            "community": forms.Select(attrs=BOOTSTRAP_SELECT),
            "address_line1": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Address Line 1"}),
            "address_line2": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Address Line 2"}),
            "city": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "City"}),
            "state": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "State"}),
            "pincode": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Pincode"}),
            "phone": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Phone Number"}),
            "alternate_phone": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Alternate Phone"}),
            "email": forms.EmailInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Personal Email"}),
            "profile_photo": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "signature": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs=BOOTSTRAP_CHECKBOX),
            "is_placement_eligible": forms.CheckboxInput(attrs=BOOTSTRAP_CHECKBOX),
            "sslc_percentage": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "100", "placeholder": "10th Percentage"},
            ),
            "sslc_year_of_passing": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "min": "1990", "max": "2030", "placeholder": "Year of Passing"},
            ),
            "sslc_board": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Board (e.g. STATE/CBSE)"}),
            "hsc_percentage": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "100", "placeholder": "12th Percentage"},
            ),
            "hsc_year_of_passing": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "min": "1990", "max": "2030", "placeholder": "Year of Passing"},
            ),
            "hsc_board": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Board (e.g. STATE/CBSE)"}),
            "diploma_percentage": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "100", "placeholder": "Diploma Percentage"},
            ),
            "diploma_year_of_passing": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "min": "1990", "max": "2030", "placeholder": "Year of Passing"},
            ),
            "ug_cgpa": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "10", "placeholder": "UG CGPA"},
            ),
            "ug_year_of_passing": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "min": "1990", "max": "2030", "placeholder": "Expected YOP"},
            ),
            "arrear_status": forms.Select(
                attrs=BOOTSTRAP_SELECT,
                choices=[
                    ("", "Select"),
                    ("ALL PASS", "All Pass"),
                    ("ARREAR", "Arrear"),
                    ("CLEARED", "Cleared"),
                    ("SA", "Standing Arrears (SA)"),
                    ("NHA", "No History of Arrears (NHA)"),
                    ("NSA", "No Standing Arrears (NSA)"),
                ],
            ),
            "arrear_count": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "min": "0", "placeholder": "Number of Arrears"},
            ),
            "pan_number": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "PAN Card Number"}),
            "placement_willing": forms.CheckboxInput(attrs=BOOTSTRAP_CHECKBOX),
            "placement_reason": forms.TextInput(
                attrs={**BOOTSTRAP_ATTRS, "placeholder": "Reason if not willing (optional)"},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from accounts.models import User
        self._original_user = None
        if self.instance.pk:
            self.fields["user"].queryset = User.objects.filter(pk=self.instance.user_id)
            self.fields["user"].required = False
            self._original_user = self.instance.user
            HIDE_WHEN_EMPTY = [
                "roll_number", "blood_group", "community",
                "address_line1", "address_line2", "city", "state", "pincode",
                "phone", "alternate_phone", "email",
                "profile_photo", "signature",
                "sslc_percentage", "sslc_year_of_passing", "sslc_board",
                "hsc_percentage", "hsc_year_of_passing", "hsc_board",
                "diploma_percentage", "diploma_year_of_passing",
                "ug_cgpa", "ug_year_of_passing",
                "arrear_status", "arrear_count", "pan_number",
                "placement_reason",
            ]
            for fname in HIDE_WHEN_EMPTY:
                if fname in self.fields and not self.is_bound:
                    val = getattr(self.instance, fname, None)
                    if val is None or val == "" or val == 0:
                        del self.fields[fname]
        else:
            assigned_users = Student.objects.filter(is_deleted=False).values_list("user_id", flat=True)
            self.fields["user"].queryset = User.objects.filter(
                role="STUDENT"
            ).exclude(pk__in=assigned_users).order_by("first_name", "last_name")

    def clean_profile_photo(self):
        return validate_image_upload(self.cleaned_data.get("profile_photo"))

    def clean_signature(self):
        return validate_image_upload(self.cleaned_data.get("signature"))

    def save(self, commit=True):
        instance = super().save(commit=False)
        if self.instance.pk and self._original_user:
            instance.user = self._original_user
        if commit:
            instance.save()
        return instance


class StudentCreateForm(forms.Form):
    first_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "First Name"}),
        label="First Name",
    )
    last_name = forms.CharField(
        max_length=150,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Last Name"}),
        label="Last Name",
    )
    user_email = forms.EmailField(
        widget=forms.EmailInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "College Email"}),
        label="Email",
    )
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Password"}),
        label="Password",
    )
    register_number = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Register Number"}),
        label="Register Number",
    )
    department = forms.ModelChoiceField(queryset=None, widget=forms.Select(attrs=BOOTSTRAP_SELECT), label="Department")
    course = forms.ModelChoiceField(queryset=None, widget=forms.Select(attrs=BOOTSTRAP_SELECT), label="Course")
    year = forms.ModelChoiceField(queryset=None, widget=forms.Select(attrs=BOOTSTRAP_SELECT), label="Year")
    section = forms.ModelChoiceField(queryset=None, widget=forms.Select(attrs=BOOTSTRAP_SELECT), label="Section")
    admission_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={**BOOTSTRAP_ATTRS, "type": "date"}, format="%Y-%m-%d"),
        label="Admission Date",
    )
    date_of_birth = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={**BOOTSTRAP_ATTRS, "type": "date"}, format="%Y-%m-%d"),
        label="Date of Birth",
    )
    gender = forms.ChoiceField(
        required=False,
        choices=[("", "Select"), ("M", "Male"), ("F", "Female"), ("O", "Other")],
        widget=forms.Select(attrs=BOOTSTRAP_SELECT),
        label="Gender",
    )
    blood_group = forms.ChoiceField(
        choices=[("", "Select Blood Group"), ("A+", "A+"), ("A-", "A-"), ("B+", "B+"), ("B-", "B-"), ("O+", "O+"), ("O-", "O-"), ("AB+", "AB+"), ("AB-", "AB-")],
        required=False,
        widget=forms.Select(attrs=BOOTSTRAP_SELECT),
        label="Blood Group",
    )
    community = forms.ChoiceField(
        choices=[("", "Select Community"), ("SC", "SC"), ("ST", "ST"), ("BC", "BC"), ("MBC", "MBC"), ("OC", "OC"), ("Other", "Other")],
        required=False,
        widget=forms.Select(attrs=BOOTSTRAP_SELECT),
        label="Community",
    )
    phone = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Phone Number"}),
        label="Phone",
    )
    alternate_phone = forms.CharField(
        max_length=15,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Alternate Phone"}),
        label="Alternate Phone",
    )
    personal_email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Personal Email"}),
        label="Personal Email",
    )
    address_line1 = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Address Line 1"}),
        label="Address Line 1",
    )
    address_line2 = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Address Line 2"}),
        label="Address Line 2",
    )
    city = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "City"}),
        label="City",
    )
    state = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "State"}),
        label="State",
    )
    pincode = forms.CharField(
        max_length=10,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Pincode"}),
        label="Pincode",
    )
    profile_photo = forms.ImageField(
        required=False,
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
        label="Profile Photo",
    )
    signature = forms.ImageField(
        required=False,
        widget=forms.ClearableFileInput(attrs={"class": "form-control"}),
        label="Signature",
    )

    def clean_profile_photo(self):
        return validate_image_upload(self.cleaned_data.get("profile_photo"))

    def clean_signature(self):
        return validate_image_upload(self.cleaned_data.get("signature"))
    sslc_percentage = forms.DecimalField(
        required=False,
        max_digits=5, decimal_places=2,
        widget=forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "100", "placeholder": "10th Percentage"}),
        label="SSLC %",
    )
    sslc_year_of_passing = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "min": "1990", "max": "2030", "placeholder": "Year"}),
        label="SSLC Year",
    )
    sslc_board = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Board (e.g. STATE/CBSE)"}),
        label="SSLC Board",
    )
    hsc_percentage = forms.DecimalField(
        required=False,
        max_digits=5, decimal_places=2,
        widget=forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "100", "placeholder": "12th Percentage"}),
        label="HSC %",
    )
    hsc_year_of_passing = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "min": "1990", "max": "2030", "placeholder": "Year"}),
        label="HSC Year",
    )
    hsc_board = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Board (e.g. STATE/CBSE)"}),
        label="HSC Board",
    )
    diploma_percentage = forms.DecimalField(
        required=False,
        max_digits=5, decimal_places=2,
        widget=forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "100", "placeholder": "Diploma Percentage"}),
        label="Diploma %",
    )
    diploma_year_of_passing = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "min": "1990", "max": "2030", "placeholder": "Year"}),
        label="Diploma Year",
    )
    ug_cgpa = forms.DecimalField(
        required=False,
        max_digits=4, decimal_places=2,
        widget=forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "10", "placeholder": "UG CGPA"}),
        label="UG CGPA",
    )
    ug_year_of_passing = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "min": "1990", "max": "2030", "placeholder": "Expected YOP"}),
        label="UG Year",
    )
    arrear_status = forms.ChoiceField(
        required=False,
        choices=[("", "Select"), ("ALL PASS", "All Pass"), ("ARREAR", "Arrear"), ("CLEARED", "Cleared"), ("SA", "Standing Arrears (SA)"), ("NHA", "No History of Arrears (NHA)"), ("NSA", "No Standing Arrears (NSA)")],
        widget=forms.Select(attrs=BOOTSTRAP_SELECT),
        label="Arrear Status",
    )
    arrear_count = forms.IntegerField(
        required=False,
        initial=0,
        widget=forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "min": "0", "placeholder": "Number of Arrears"}),
        label="Arrear Count",
    )
    pan_number = forms.CharField(
        max_length=10,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "PAN Card Number"}),
        label="PAN Number",
    )
    placement_willing = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs=BOOTSTRAP_CHECKBOX),
        label="Placement Willing",
    )
    placement_reason = forms.CharField(
        max_length=255,
        required=False,
        widget=forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Reason if not willing (optional)"}),
        label="Placement Reason",
    )
    is_active = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs=BOOTSTRAP_CHECKBOX),
        label="Active",
    )
    is_placement_eligible = forms.BooleanField(
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs=BOOTSTRAP_CHECKBOX),
        label="Placement Eligible",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from academics.models import Department, Course, Year, Section
        self.fields["department"].queryset = Department.objects.filter(is_active=True)
        self.fields["course"].queryset = Course.objects.none()
        self.fields["year"].queryset = Year.objects.none()
        self.fields["section"].queryset = Section.objects.none()


class SemesterMarksForm(forms.ModelForm):
    class Meta:
        model = SemesterMarks
        fields = [
            "student",
            "semester",
            "subjects_data",
            "cgpa",
            "sgpa",
            "result",
        ]
        widgets = {
            "student": forms.Select(attrs=BOOTSTRAP_SELECT),
            "semester": forms.Select(attrs=BOOTSTRAP_SELECT),
            "subjects_data": forms.Textarea(
                attrs={
                    **BOOTSTRAP_ATTRS,
                    "rows": 8,
                    "placeholder": '{"subject_code": {"name": "Subject Name", "marks": 85, "max_marks": 100, "grade": "A"}}',
                },
            ),
            "cgpa": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "10"},
            ),
            "sgpa": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "max": "10"},
            ),
            "result": forms.Select(attrs=BOOTSTRAP_SELECT),
        }


class StudentSkillForm(forms.ModelForm):
    class Meta:
        model = StudentSkill
        fields = [
            "skill_name",
            "proficiency",
            "years_of_experience",
            "certified",
            "certificate_file",
        ]
        widgets = {
            "skill_name": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Skill Name"}),
            "proficiency": forms.Select(attrs=BOOTSTRAP_SELECT),
            "years_of_experience": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "step": "0.5", "min": "0"},
            ),
            "certified": forms.CheckboxInput(attrs=BOOTSTRAP_CHECKBOX),
            "certificate_file": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class StudentProjectForm(forms.ModelForm):
    class Meta:
        model = StudentProject
        fields = [
            "title",
            "description",
            "technologies",
            "start_date",
            "end_date",
            "guide_name",
            "is_ongoing",
            "github_url",
            "live_url",
        ]
        widgets = {
            "title": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Project Title"}),
            "description": forms.Textarea(attrs={**BOOTSTRAP_ATTRS, "rows": 4, "placeholder": "Description"}),
            "technologies": forms.TextInput(
                attrs={**BOOTSTRAP_ATTRS, "placeholder": "Comma-separated technologies"},
            ),
            "start_date": forms.DateInput(
                attrs={**BOOTSTRAP_ATTRS, "type": "date"},
                format="%Y-%m-%d",
            ),
            "end_date": forms.DateInput(
                attrs={**BOOTSTRAP_ATTRS, "type": "date"},
                format="%Y-%m-%d",
            ),
            "guide_name": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Guide Name"}),
            "is_ongoing": forms.CheckboxInput(attrs=BOOTSTRAP_CHECKBOX),
            "github_url": forms.URLInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "GitHub URL"}),
            "live_url": forms.URLInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Live URL"}),
        }


class StudentCertificationForm(forms.ModelForm):
    class Meta:
        model = StudentCertification
        fields = [
            "name",
            "issuing_organization",
            "issue_date",
            "expiry_date",
            "credential_id",
            "credential_url",
            "certificate_file",
        ]
        widgets = {
            "name": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Certification Name"}),
            "issuing_organization": forms.TextInput(
                attrs={**BOOTSTRAP_ATTRS, "placeholder": "Issuing Organization"},
            ),
            "issue_date": forms.DateInput(
                attrs={**BOOTSTRAP_ATTRS, "type": "date"},
                format="%Y-%m-%d",
            ),
            "expiry_date": forms.DateInput(
                attrs={**BOOTSTRAP_ATTRS, "type": "date"},
                format="%Y-%m-%d",
            ),
            "credential_id": forms.TextInput(
                attrs={**BOOTSTRAP_ATTRS, "placeholder": "Credential ID"},
            ),
            "credential_url": forms.URLInput(
                attrs={**BOOTSTRAP_ATTRS, "placeholder": "Credential URL"},
            ),
            "certificate_file": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }


class StudentLanguageForm(forms.ModelForm):
    class Meta:
        model = StudentLanguage
        fields = ["language", "proficiency"]
        widgets = {
            "language": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Language"}),
            "proficiency": forms.Select(attrs=BOOTSTRAP_SELECT),
        }


class StudentPlacementHistoryForm(forms.ModelForm):
    class Meta:
        model = StudentPlacementHistory
        fields = [
            "company_name",
            "designation",
            "package_lpa",
            "year_of_joining",
            "status",
        ]
        widgets = {
            "company_name": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Company Name"}),
            "designation": forms.TextInput(attrs={**BOOTSTRAP_ATTRS, "placeholder": "Designation"}),
            "package_lpa": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "step": "0.01", "min": "0", "placeholder": "Package (LPA)"},
            ),
            "year_of_joining": forms.NumberInput(
                attrs={**BOOTSTRAP_ATTRS, "min": "2000", "max": "2099", "placeholder": "Year"},
            ),
            "status": forms.Select(attrs=BOOTSTRAP_SELECT),
        }


class StudentArrearHistoryForm(forms.ModelForm):
    class Meta:
        model = StudentArrearHistory
        fields = ["semester", "arrear_count", "cleared_count", "standing_arrears"]
        widgets = {
            "semester": forms.Select(attrs=BOOTSTRAP_SELECT),
            "arrear_count": forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "min": "0"}),
            "cleared_count": forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "min": "0"}),
            "standing_arrears": forms.NumberInput(attrs={**BOOTSTRAP_ATTRS, "min": "0"}),
        }


class StudentCSVImportForm(forms.Form):
    csv_file = forms.FileField(
        label="CSV or Excel File",
        help_text="Upload a CSV (.csv) or Excel (.xlsx) placement database file. Department and Course are auto-detected from Branch/Degree columns.",
        widget=forms.ClearableFileInput(attrs={**BOOTSTRAP_ATTRS, "accept": ".csv,.xlsx,.xls"}),
    )
    department = forms.ModelChoiceField(
        label="Department",
        queryset=None,
        required=False,
        empty_label="-- All Departments --",
        widget=forms.Select(attrs=BOOTSTRAP_SELECT),
    )
    year = forms.ChoiceField(
        label="Year of Study",
        choices=[
            ("", "-- Select Year --"),
            ("1", "I Year"),
            ("2", "II Year"),
            ("3", "III Year"),
            ("4", "IV Year"),
        ],
        initial="3",
        widget=forms.Select(attrs=BOOTSTRAP_SELECT),
    )
    section = forms.ModelChoiceField(
        label="Section",
        queryset=None,
        required=False,
        empty_label="-- All Sections --",
        widget=forms.Select(attrs=BOOTSTRAP_SELECT),
    )

    def clean_csv_file(self):
        return validate_csv_upload(self.cleaned_data.get("csv_file"))


class StudentSearchForm(forms.Form):
    q = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={
                **BOOTSTRAP_ATTRS,
                "placeholder": "Search by name, register number, or phone...",
            },
        ),
    )
    department = forms.CharField(required=False, widget=forms.Select(attrs=BOOTSTRAP_SELECT))
    year = forms.CharField(required=False, widget=forms.Select(attrs=BOOTSTRAP_SELECT))
    section = forms.CharField(required=False, widget=forms.Select(attrs=BOOTSTRAP_SELECT))
    is_active = forms.NullBooleanField(
        required=False,
        widget=forms.Select(
            attrs=BOOTSTRAP_SELECT,
            choices=[
                ("", "All"),
                ("true", "Active"),
                ("false", "Inactive"),
            ],
        ),
    )
    is_placement_eligible = forms.NullBooleanField(
        required=False,
        widget=forms.Select(
            attrs=BOOTSTRAP_SELECT,
            choices=[
                ("", "All"),
                ("true", "Eligible"),
                ("false", "Not Eligible"),
            ],
        ),
    )
