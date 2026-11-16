from django import forms
from django.contrib.auth import get_user_model

from common.validators import validate_document_upload

from .models import Document, DocumentCategory, DocumentAccess

User = get_user_model()


class DocumentCategoryForm(forms.ModelForm):
    class Meta:
        model = DocumentCategory
        fields = ['name', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }


class DocumentForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = [
            'title', 'category', 'file', 'department',
            'is_public', 'description'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-select'}),
            'file': forms.ClearableFileInput(attrs={
                'class': 'form-control'
            }),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'is_public': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3
            }),
        }

    def clean_file(self):
        return validate_document_upload(self.cleaned_data.get('file'))


class DocumentAccessForm(forms.ModelForm):
    class Meta:
        model = DocumentAccess
        fields = ['user', 'access_level', 'expires_at']
        widgets = {
            'user': forms.Select(attrs={'class': 'form-select'}),
            'access_level': forms.Select(attrs={'class': 'form-select'}),
            'expires_at': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local'
            }),
        }


class DocumentSearchForm(forms.Form):
    query = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Search documents...'
        })
    )
    category = forms.ModelChoiceField(
        queryset=DocumentCategory.objects.filter(is_active=True),
        required=False,
        widget=forms.Select(attrs={'class': 'form-select'}),
        empty_label='All Categories'
    )
    file_type = forms.ChoiceField(
        required=False,
        choices=[
            ('', 'All Types'),
            ('PDF', 'PDF'),
            ('Word Document', 'Word'),
            ('Excel Spreadsheet', 'Excel'),
            ('PowerPoint Presentation', 'PowerPoint'),
            ('Image', 'Image'),
            ('Other', 'Other'),
        ],
        widget=forms.Select(attrs={'class': 'form-select'})
    )
