from django import forms

from common.validators import validate_document_upload, validate_image_upload

from .models import Company, CompanyHR, CompanyDocument, CompanyVisit, CompanyFeedback


class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ['name', 'logo', 'website', 'email', 'phone', 'address', 'city', 'state',
                  'pincode', 'industry', 'company_type', 'description', 'established_year',
                  'employee_count', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'logo': forms.FileInput(attrs={'class': 'form-control'}),
            'website': forms.URLInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'address': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'city': forms.TextInput(attrs={'class': 'form-control'}),
            'state': forms.TextInput(attrs={'class': 'form-control'}),
            'pincode': forms.TextInput(attrs={'class': 'form-control'}),
            'industry': forms.Select(attrs={'class': 'form-select'}),
            'company_type': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'established_year': forms.NumberInput(attrs={'class': 'form-control'}),
            'employee_count': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

    def clean_logo(self):
        return validate_image_upload(self.cleaned_data.get('logo'))


class CompanyHRForm(forms.ModelForm):
    class Meta:
        model = CompanyHR
        fields = ['company', 'name', 'designation', 'phone', 'email', 'is_primary', 'is_active']
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'designation': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'is_primary': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class CompanyDocumentForm(forms.ModelForm):
    class Meta:
        model = CompanyDocument
        fields = ['company', 'title', 'document_type', 'file']
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'document_type': forms.Select(attrs={'class': 'form-select'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def clean_file(self):
        return validate_document_upload(self.cleaned_data.get('file'))


class CompanyVisitForm(forms.ModelForm):
    class Meta:
        model = CompanyVisit
        fields = ['company', 'academic_year', 'visit_date', 'purpose', 'description', 'feedback', 'rating']
        widgets = {
            'company': forms.Select(attrs={'class': 'form-select'}),
            'academic_year': forms.Select(attrs={'class': 'form-select'}),
            'visit_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'purpose': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'feedback': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
        }


class CompanyFeedbackForm(forms.ModelForm):
    class Meta:
        model = CompanyFeedback
        fields = ['company_visit', 'feedback_type', 'rating', 'comments']
        widgets = {
            'company_visit': forms.Select(attrs={'class': 'form-select'}),
            'feedback_type': forms.Select(attrs={'class': 'form-select'}),
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'comments': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
