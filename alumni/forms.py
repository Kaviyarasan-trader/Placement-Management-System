from django import forms
from .models import AlumniProfile, AlumniEvent, AlumniFeedback


class AlumniProfileForm(forms.ModelForm):
    class Meta:
        model = AlumniProfile
        fields = [
            'department', 'course', 'passing_year', 'graduation_year',
            'current_company', 'current_designation', 'current_location',
            'phone', 'email', 'linkedin_url', 'is_mentor', 'mentor_areas',
        ]
        widgets = {
            'department': forms.Select(attrs={'class': 'form-select'}),
            'course': forms.Select(attrs={'class': 'form-select'}),
            'passing_year': forms.NumberInput(attrs={'class': 'form-control'}),
            'graduation_year': forms.NumberInput(attrs={'class': 'form-control'}),
            'current_company': forms.TextInput(attrs={'class': 'form-control'}),
            'current_designation': forms.TextInput(attrs={'class': 'form-control'}),
            'current_location': forms.TextInput(attrs={'class': 'form-control'}),
            'phone': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'linkedin_url': forms.URLInput(attrs={'class': 'form-control'}),
            'is_mentor': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'mentor_areas': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }


class AlumniEventForm(forms.ModelForm):
    class Meta:
        model = AlumniEvent
        fields = ['title', 'description', 'event_date', 'venue', 'organizer']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'event_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'venue': forms.TextInput(attrs={'class': 'form-control'}),
            'organizer': forms.TextInput(attrs={'class': 'form-control'}),
        }


class AlumniFeedbackForm(forms.ModelForm):
    class Meta:
        model = AlumniFeedback
        fields = ['feedback_type', 'rating', 'comments']
        widgets = {
            'feedback_type': forms.Select(attrs={'class': 'form-select'}),
            'rating': forms.NumberInput(attrs={'class': 'form-control', 'min': 1, 'max': 5}),
            'comments': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
