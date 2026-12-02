from django import forms

from common.validators import validate_training_material

from .models import TrainingCategory, TrainingProgram, TrainingSession


class TrainingCategoryForm(forms.ModelForm):
    class Meta:
        model = TrainingCategory
        fields = ['name', 'description', 'icon_class', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'icon_class': forms.TextInput(attrs={'class': 'form-control'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class TrainingProgramForm(forms.ModelForm):
    class Meta:
        model = TrainingProgram
        fields = [
            'title', 'category', 'description', 'trainer_name', 'duration_hours',
            'start_date', 'end_date', 'academic_year', 'departments', 'eligible_years',
            'max_participants', 'status',
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'trainer_name': forms.TextInput(attrs={'class': 'form-control'}),
            'duration_hours': forms.NumberInput(attrs={'class': 'form-control'}),
            'start_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'end_date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'academic_year': forms.Select(attrs={'class': 'form-select'}),
            'departments': forms.SelectMultiple(attrs={'class': 'form-select', 'size': '5'}),
            'eligible_years': forms.TextInput(attrs={'class': 'form-control'}),
            'max_participants': forms.NumberInput(attrs={'class': 'form-control'}),
            'status': forms.Select(attrs={'class': 'form-select'}),
        }


class TrainingSessionForm(forms.ModelForm):
    class Meta:
        model = TrainingSession
        fields = ['session_number', 'title', 'date', 'start_time', 'end_time', 'topic', 'materials_file']
        widgets = {
            'session_number': forms.NumberInput(attrs={'class': 'form-control'}),
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'date': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'class': 'form-control', 'type': 'time'}),
            'topic': forms.TextInput(attrs={'class': 'form-control'}),
            'materials_file': forms.FileInput(attrs={'class': 'form-control'}),
        }

    def clean_materials_file(self):
        return validate_training_material(self.cleaned_data.get('materials_file'))


class TrainingAttendanceForm(forms.Form):
    pass
