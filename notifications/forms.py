from django import forms
from django.contrib.auth import get_user_model

from .models import Notification, NotificationTemplate
from .services import get_allowed_recipient_groups, get_allowed_users_queryset

User = get_user_model()


class NotificationForm(forms.ModelForm):
    recipients = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        widget=forms.SelectMultiple(attrs={'class': 'form-select', 'size': '8'}),
        required=False,
        help_text='Select individual recipients',
    )
    recipient_groups = forms.MultipleChoiceField(
        choices=[],
        widget=forms.CheckboxSelectMultiple,
        required=False,
        help_text='Select recipient groups',
    )

    class Meta:
        model = Notification
        fields = ['title', 'message', 'notification_type', 'priority', 'link']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter notification title'}),
            'message': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Enter notification message...'}),
            'notification_type': forms.Select(attrs={'class': 'form-select'}),
            'priority': forms.Select(attrs={'class': 'form-select'}),
            'link': forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https:// (optional)'}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        groups = get_allowed_recipient_groups(user) if user else []
        self.fields['recipient_groups'].choices = [(g['key'], g['label']) for g in groups]
        self.allowed_groups = groups
        allowed_qs = get_allowed_users_queryset(user) if user else User.objects.none()
        self.fields['recipients'].queryset = allowed_qs
        self.fields['recipients'].label_from_instance = lambda u: (
            f"{u.get_full_name() or u.email} ({u.get_role_display()}) - {u.email}"
        )

    def clean(self):
        cleaned = super().clean()
        recipients = cleaned.get('recipients') or []
        groups = cleaned.get('recipient_groups') or []
        if not recipients and not groups:
            raise forms.ValidationError('Please select at least one recipient or recipient group.')
        # Validate group keys are allowed
        allowed_keys = {k for k, _ in self.fields['recipient_groups'].choices}
        bad = [g for g in groups if g not in allowed_keys]
        if bad:
            raise forms.ValidationError('Invalid recipient group selection.')
        return cleaned


class BulkNotificationForm(forms.Form):
    title = forms.CharField(
        max_length=255,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter notification title'}),
    )
    message = forms.CharField(
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'placeholder': 'Enter notification message...'}),
    )
    notification_type = forms.ChoiceField(
        choices=Notification.NOTIFICATION_TYPE_CHOICES,
        initial='SYSTEM',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    priority = forms.ChoiceField(
        choices=Notification.PRIORITY_CHOICES,
        initial='MEDIUM',
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    link = forms.URLField(
        required=False,
        widget=forms.URLInput(attrs={'class': 'form-control', 'placeholder': 'https:// (optional)'}),
    )
    recipients = forms.ModelMultipleChoiceField(
        queryset=User.objects.none(),
        widget=forms.SelectMultiple(attrs={'class': 'form-select', 'size': '8'}),
        required=False,
    )
    recipient_groups = forms.MultipleChoiceField(
        choices=[],
        widget=forms.CheckboxSelectMultiple,
        required=False,
    )

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        groups = get_allowed_recipient_groups(user) if user else []
        self.fields['recipient_groups'].choices = [(g['key'], g['label']) for g in groups]
        self.allowed_groups = groups
        allowed_qs = get_allowed_users_queryset(user) if user else User.objects.none()
        self.fields['recipients'].queryset = allowed_qs
        self.fields['recipients'].label_from_instance = lambda u: (
            f"{u.get_full_name() or u.email} ({u.get_role_display()}) - {u.email}"
        )

    def clean(self):
        cleaned = super().clean()
        recipients = cleaned.get('recipients') or []
        groups = cleaned.get('recipient_groups') or []
        if not recipients and not groups:
            raise forms.ValidationError('Please select at least one recipient or recipient group.')
        allowed_keys = {k for k, _ in self.fields['recipient_groups'].choices}
        bad = [g for g in groups if g not in allowed_keys]
        if bad:
            raise forms.ValidationError('Invalid recipient group selection.')
        return cleaned


class NotificationTemplateForm(forms.ModelForm):
    class Meta:
        model = NotificationTemplate
        fields = ['name', 'template_type', 'subject', 'body_template', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'template_type': forms.Select(attrs={'class': 'form-select'}),
            'subject': forms.TextInput(attrs={'class': 'form-control'}),
            'body_template': forms.Textarea(attrs={'class': 'form-control', 'rows': 6}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
