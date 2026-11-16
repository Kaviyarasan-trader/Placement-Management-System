from django import forms
from .models import AcademicYear, Department, Course, Year, Section, Semester, PlacementConfig


class AcademicYearForm(forms.ModelForm):
    class Meta:
        model = AcademicYear
        fields = ['year_name', 'start_date', 'end_date', 'is_current']
        widgets = {
            'year_name': forms.TextInput(attrs={'class': 'form-control'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'is_current': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class DepartmentForm(forms.ModelForm):
    hod_first_name = forms.CharField(
        max_length=150, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
    )
    hod_last_name = forms.CharField(
        max_length=150, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
    )
    hod_email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'}),
    )
    hod_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'}),
    )
    hod_confirm_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm password'}),
    )

    class Meta:
        model = Department
        fields = ['name', 'code', 'description', 'established_year', 'hod_phone',
                  'office_location', 'intake_capacity', 'nba_accredited', 'naac_grade', 'website', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'established_year': forms.NumberInput(attrs={'class': 'form-control', 'min': 1900, 'max': 2030}),
            'hod_phone': forms.TextInput(attrs={'class': 'form-control', 'maxlength': 15}),
            'office_location': forms.TextInput(attrs={'class': 'form-control'}),
            'intake_capacity': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'nba_accredited': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'naac_grade': forms.Select(attrs={'class': 'form-select'}),
            'website': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https://'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['hod_first_name'].initial = self.instance.hod.first_name
            self.fields['hod_last_name'].initial = self.instance.hod.last_name
            self.fields['hod_email'].initial = self.instance.hod.email
            self.fields['hod_password'].widget.attrs['placeholder'] = 'Leave blank to keep current'
            self.fields['hod_confirm_password'].widget.attrs['placeholder'] = 'Leave blank to keep current'
        else:
            self.fields.pop('hod', None)

    def clean(self):
        cleaned_data = super().clean()
        hod = cleaned_data.get('hod')
        hod_email = cleaned_data.get('hod_email')
        hod_password = cleaned_data.get('hod_password')
        hod_confirm = cleaned_data.get('hod_confirm_password')

        if not hod and not self.instance.pk:
            if not hod_email:
                return cleaned_data
            if not cleaned_data.get('hod_first_name'):
                self.add_error('hod_first_name', 'Required when creating a new HOD account.')
            if not hod_password:
                self.add_error('hod_password', 'Required when creating a new HOD account.')

        if hod_password and hod_password != hod_confirm:
            self.add_error('hod_confirm_password', 'Passwords do not match.')

        if self.instance.pk and not hod_password and hod_confirm:
            self.add_error('hod_password', 'Please enter a new password.')

        return cleaned_data


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['name', 'code', 'department', 'programme_type', 'degree',
                  'duration_years', 'total_semesters', 'total_credits', 'intake',
                  'affiliated_university', 'accreditation', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'code': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'course_type': forms.Select(attrs={'class': 'form-select'}),
            'programme_type': forms.Select(attrs={'class': 'form-select'}),
            'degree': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., BCA, B.Sc, B.Com'}),
            'duration_years': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 8}),
            'total_semesters': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 16}),
            'total_credits': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'intake': forms.NumberInput(attrs={'class': 'form-control', 'min': 1}),
            'affiliated_university': forms.TextInput(attrs={'class': 'form-control'}),
            'accreditation': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class YearForm(forms.ModelForm):
    class Meta:
        model = Year
        fields = ['course', 'year_number', 'name', 'is_active']
        widgets = {
            'course': forms.Select(attrs={'class': 'form-select'}),
            'year_number': forms.NumberInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class SectionForm(forms.ModelForm):
    name = forms.CharField(
        max_length=10,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., A'}),
    )
    academic_year = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., 2025-2026'}),
    )
    year_number = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 6, 'placeholder': 'e.g., 3'}),
    )
    year_name = forms.CharField(
        required=False,
        max_length=50,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g., III Year'}),
    )
    department = forms.ModelChoiceField(
        queryset=None,
        required=False,
        empty_label="-- All Departments --",
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    advisor_first_name = forms.CharField(
        max_length=150, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'First name'}),
    )
    advisor_last_name = forms.CharField(
        max_length=150, required=False,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Last name'}),
    )
    advisor_email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'Email address'}),
    )
    advisor_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Enter password'}),
    )
    advisor_confirm_password = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'class': 'form-control', 'placeholder': 'Confirm password'}),
    )

    def __init__(self, *args, **kwargs):
        self.user_role = kwargs.pop('user_role', None)
        super().__init__(*args, **kwargs)
        self.fields['year'].required = False
        if self.instance and self.instance.pk:
            self.fields['department'].initial = self.instance.year.course.department
            self.fields['year_number'].initial = self.instance.year.year_number
            self.fields['year_name'].initial = self.instance.year.name
            if self.instance.class_advisor:
                self.fields['advisor_first_name'].initial = self.instance.class_advisor.first_name
                self.fields['advisor_last_name'].initial = self.instance.class_advisor.last_name
                self.fields['advisor_email'].initial = self.instance.class_advisor.email
                self.fields['advisor_password'].widget.attrs['placeholder'] = 'Leave blank to keep current'
                self.fields['advisor_confirm_password'].widget.attrs['placeholder'] = 'Leave blank to keep current'

    def clean(self):
        cleaned_data = super().clean()
        advisor_password = cleaned_data.get('advisor_password')
        advisor_confirm = cleaned_data.get('advisor_confirm_password')
        if not self.instance.pk:
            if not cleaned_data.get('advisor_email'):
                return cleaned_data
            if not cleaned_data.get('advisor_first_name'):
                self.add_error('advisor_first_name', 'Required when creating a new advisor account.')
            if not advisor_password:
                self.add_error('advisor_password', 'Required when creating a new advisor account.')
        if advisor_password and advisor_password != advisor_confirm:
            self.add_error('advisor_confirm_password', 'Passwords do not match.')
        if self.instance.pk and not advisor_password and advisor_confirm:
            self.add_error('advisor_password', 'Please enter a new password.')
        return cleaned_data

    def save(self, commit=True):
        department = self.cleaned_data.get('department')
        year_number = self.cleaned_data.get('year_number')
        year_name = self.cleaned_data.get('year_name')
        section_name = self.cleaned_data.get('name', '').strip().upper()

        if department and year_number:
            from .models import Course
            course = Course.objects.filter(department=department).first()
            if course:
                year_obj, _ = Year.objects.get_or_create(
                    course=course, year_number=year_number,
                    defaults={'name': year_name or f'Year {year_number}', 'is_active': True},
                )
            else:
                course = Course.objects.create(
                    name=department.name, code=department.code, department=department,
                    degree='BCA', is_active=True,
                )
                year_obj, _ = Year.objects.get_or_create(
                    course=course, year_number=year_number,
                    defaults={'name': year_name or f'Year {year_number}', 'is_active': True},
                )
        else:
            year_obj = self.cleaned_data.get('year')

        instance = super().save(commit=False)
        instance.year = year_obj
        instance.name = section_name
        if commit:
            instance.save()
        return instance

    class Meta:
        model = Section
        fields = ['name', 'year', 'academic_year', 'max_strength',
                  'room_number', 'shift', 'is_lab_section', 'notes', 'is_active']
        widgets = {
            'year': forms.Select(attrs={'class': 'form-select'}),
            'academic_year': forms.Select(attrs={'class': 'form-select'}),
            'max_strength': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 200}),
            'room_number': forms.TextInput(attrs={'class': 'form-control'}),
            'shift': forms.Select(attrs={'class': 'form-select'}),
            'is_lab_section': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class SemesterForm(forms.ModelForm):
    class Meta:
        model = Semester
        fields = ['year', 'semester_number', 'name', 'start_date', 'end_date', 'is_current']
        widgets = {
            'year': forms.Select(attrs={'class': 'form-select'}),
            'semester_number': forms.NumberInput(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'is_current': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class PlacementConfigForm(forms.ModelForm):
    class Meta:
        model = PlacementConfig
        fields = [
            'academic_year', 'min_cgpa', 'max_standing_arrears',
            'max_history_arrears', 'eligible_years', 'departments_all',
            'eligible_departments', 'is_active',
        ]
        widgets = {
            'academic_year': forms.Select(attrs={'class': 'form-select'}),
            'min_cgpa': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'max_standing_arrears': forms.NumberInput(attrs={'class': 'form-control'}),
            'max_history_arrears': forms.NumberInput(attrs={'class': 'form-control'}),
            'eligible_years': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'e.g. 3'}),
            'departments_all': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'eligible_departments': forms.SelectMultiple(attrs={'class': 'form-select', 'size': '5'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
