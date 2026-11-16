from django import forms

from common.validators import validate_resume_upload

from .models import PlacementDrive, PlacementRegistration, PlacementApplication, PlacementResult


class PlacementDriveForm(forms.ModelForm):
    class Meta:
        model = PlacementDrive
        fields = [
            'company', 'title', 'description', 'academic_year', 'drive_date',
            'registration_deadline', 'package_min', 'package_max', 'bond_details',
            'job_role', 'job_description', 'experience_required', 'skills_required',
            'departments', 'eligible_years', 'min_10th_percentage', 'min_11th_percentage', 'min_12th_percentage', 'status',
        ]
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'academic_year': forms.Select(attrs={'class': 'form-select'}),
            'drive_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'registration_deadline': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}, format='%Y-%m-%d'),
            'package_min': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'package_max': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'bond_details': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'job_role': forms.TextInput(attrs={'class': 'form-control'}),
            'job_description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
            'experience_required': forms.TextInput(attrs={'class': 'form-control'}),
            'skills_required': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'departments': forms.SelectMultiple(attrs={'class': 'form-select', 'size': '5'}),
            'eligible_years': forms.TextInput(attrs={'class': 'form-control'}),
            'min_10th_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '100', 'placeholder': 'Min 10th %'}),
            'min_11th_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '100', 'placeholder': 'Min 11th %'}),
            'min_12th_percentage': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': '0', 'max': '100', 'placeholder': 'Min 12th %'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['academic_year'].required = False
        self.fields['departments'].required = False
        self.fields['registration_deadline'].required = False
        self.fields['package_min'].required = False
        self.fields['package_max'].required = False
        self.fields['bond_details'].required = False
        self.fields['job_description'].required = False
        self.fields['experience_required'].required = False
        self.fields['skills_required'].required = False
        self.fields['eligible_years'].required = False
        self.fields['min_10th_percentage'].required = False
        self.fields['min_11th_percentage'].required = False
        self.fields['min_12th_percentage'].required = False
        self.fields['description'].required = False
        self.fields['status'].required = False
        if not self.instance.pk:
            self.fields['status'].initial = 'REGISTRATION_OPEN'


class PlacementRegistrationForm(forms.ModelForm):
    class Meta:
        model = PlacementRegistration
        fields = ['cancellation_reason']
        widgets = {
            'cancellation_reason': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }


class PlacementApplicationForm(forms.ModelForm):
    class Meta:
        model = PlacementApplication
        fields = ['notes']
        widgets = {
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class PlacementResultForm(forms.ModelForm):
    class Meta:
        model = PlacementResult
        fields = [
            'drive', 'student', 'result', 'package_offered', 'designation_offered',
            'offer_letter', 'offer_date', 'joining_date', 'acceptance_deadline',
        ]
        widgets = {
            'drive': forms.Select(attrs={'class': 'form-select'}),
            'student': forms.Select(attrs={'class': 'form-select'}),
            'result': forms.Select(attrs={'class': 'form-select'}),
            'package_offered': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01'}),
            'designation_offered': forms.TextInput(attrs={'class': 'form-control'}),
            'offer_letter': forms.FileInput(attrs={'class': 'form-control'}),
            'offer_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'joining_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'acceptance_deadline': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }

    def clean_offer_letter(self):
        return validate_resume_upload(self.cleaned_data.get('offer_letter'))
