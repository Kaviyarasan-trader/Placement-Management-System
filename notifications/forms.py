from django import forms
from django.contrib.auth import get_user_model
from .models import Notification, NotificationTemplate

User = get_user_model()


class NotificationForm(forms.ModelForm):
    recipients = forms.ModelMultipleChoiceField(
        queryset=User.objects.filter(is_active=True),
        widget=forms.SelectMultiple(attrs={'class': 'form-control'}),
        required=False,
        help_text='Select specific recipients (leave empty to use bulk options below)'
    )
    send_to_all_students = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        help_text='Send to all active students'
    )
    send_to_all_faculty = forms.BooleanField(
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        help_text='Send to all active faculty members'
    )

    class Meta:
        model = Notification
        fields = [
            'title', 'message', 'notification_type', 'priority', 'link'
        ]
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 5}),
            'notification_type': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'link': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://'
            }),
        }

    def clean(self):
        cleaned_data = super().clean()
        recipients = cleaned_data.get('recipients')
        send_all_students = cleaned_data.get('send_to_all_students')
        send_all_faculty = cleaned_data.get('send_to_all_faculty')

        if not recipients and not send_all_students and not send_all_faculty:
            raise forms.ValidationError(
                'Please select recipients, or choose "Send to all students/faculty".'
            )
        return cleaned_data


class BulkNotificationForm(forms.Form):
    BROADCAST_CHOICES = [
        ('ALL', 'All Users'),
        ('STUDENTS', 'All Students'),
        ('FACULTY', 'All Faculty'),
        ('DEPARTMENT', 'By Department'),
        ('YEAR', 'By Passing Year'),
        ('GROUP', 'Specific Group'),
    ]

    broadcast_to = forms.ChoiceField(
        choices=BROADCAST_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        help_text='Select who to send the notification to'
    )
    title = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control'})
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 5})
    )
    notification_type = forms.ChoiceField(
        choices=Notification.NOTIFICATION_TYPE_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial='SYSTEM'
    )
    priority = forms.ChoiceField(
        choices=Notification.PRIORITY_CHOICES,
        widget=forms.Select(attrs={'class': 'form-select'}),
        initial='MEDIUM'
    )
    link = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={
            'class': 'form-control',
            'placeholder': 'https://'
        })
    )
    department = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Enter department name'
        }),
        help_text='Required if broadcast is "By Department"'
    )
    passing_year = forms.IntegerField(
        required=False,
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        help_text='Required if broadcast is "By Passing Year"'
    )

    def clean(self):
        cleaned_data = super().clean()
        broadcast = cleaned_data.get('broadcast_to')

        if broadcast == 'DEPARTMENT' and not cleaned_data.get('department'):
            raise forms.ValidationError(
                'Department name is required when broadcasting to a specific department.'
            )
        if broadcast == 'YEAR' and not cleaned_data.get('passing_year'):
            raise forms.ValidationError(
                'Passing year is required when broadcasting to a specific year.'
            )
        return cleaned_data


class NotificationTemplateForm(forms.ModelForm):
    class Meta:
        model = NotificationTemplate
        fields = ['name', 'template_type', 'subject', 'body_template', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'template_type': forms.Select(attrs={'class': 'form-select'}),
            'subject': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Notification subject'
            }),
            'body_template': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 10,
                'placeholder': 'Use {placeholder} syntax for variables'
            }),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
