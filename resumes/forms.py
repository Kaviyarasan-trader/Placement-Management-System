import json

from django import forms

from common.validators import (
    RESUME_EXTENSIONS,
    validate_image_upload,
    validate_uploaded_file,
)

from .models import Resume, ResumeTemplate


class ResumeForm(forms.ModelForm):
    summary = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Career objective..."}),
        label="Career Objective / Summary",
    )
    technical_skills = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Programming languages, frameworks, tools..."}),
        label="Technical Skills",
    )
    soft_skills = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Leadership, Communication, Teamwork..."}),
        label="Soft Skills",
    )
    languages = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g., English (Fluent), Hindi (Native), Tamil (Conversational)"}),
        label="Languages",
    )

    class Meta:
        model = Resume
        fields = [
            "title",
            "template",
            "objective",
            "education_data",
            "experience_data",
            "skills_data",
            "projects_data",
            "certifications_data",
            "languages_data",
            "achievements",
            "declaration",
        ]
        widgets = {
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "Resume Title"}),
            "template": forms.Select(attrs={"class": "form-select"}),
            "objective": forms.HiddenInput(),
            "education_data": forms.HiddenInput(),
            "experience_data": forms.HiddenInput(),
            "skills_data": forms.HiddenInput(),
            "projects_data": forms.HiddenInput(),
            "certifications_data": forms.HiddenInput(),
            "languages_data": forms.HiddenInput(),
            "achievements": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Key achievements..."}),
            "declaration": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["template"].queryset = ResumeTemplate.objects.filter(is_active=True)
        self.fields["template"].required = False
        self.fields["template"].empty_label = "-- Select Template --"
        self.fields["education_data"].required = False
        self.fields["experience_data"].required = False
        self.fields["skills_data"].required = False
        self.fields["projects_data"].required = False
        self.fields["certifications_data"].required = False
        self.fields["languages_data"].required = False
        self.fields["achievements"].required = False
        self.fields["declaration"].required = False
        self.fields["title"].required = False
        if self.instance and self.instance.pk:
            self.fields["summary"].initial = self.instance.objective or ""
            skills = self.instance.skills_data or []
            tech = []
            soft = []
            if isinstance(skills, list):
                for s in skills:
                    if isinstance(s, dict):
                        if s.get("type") == "soft":
                            soft.append(s.get("name", ""))
                        else:
                            tech.append(s.get("name", ""))
                    elif isinstance(s, str):
                        tech.append(s)
            self.fields["technical_skills"].initial = ", ".join(tech)
            self.fields["soft_skills"].initial = ", ".join(soft)
            langs = self.instance.languages_data or []
            if isinstance(langs, list):
                lang_strs = []
                for l in langs:
                    if isinstance(l, dict):
                        lang_strs.append(l.get("name", ""))
                    elif isinstance(l, str):
                        lang_strs.append(l)
                self.fields["languages"].initial = ", ".join(lang_strs)
            else:
                self.fields["languages"].initial = ""

    def clean(self):
        cleaned = super().clean()
        cleaned["objective"] = cleaned.get("summary", "")
        tech_str = cleaned.get("technical_skills", "")
        soft_str = cleaned.get("soft_skills", "")
        skills = []
        if tech_str:
            for s in tech_str.split(","):
                s = s.strip()
                if s:
                    skills.append({"name": s, "type": "technical"})
        if soft_str:
            for s in soft_str.split(","):
                s = s.strip()
                if s:
                    skills.append({"name": s, "type": "soft"})
        cleaned["skills_data"] = skills
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.objective = self.cleaned_data.get("objective", "")
        instance.skills_data = self.cleaned_data.get("skills_data", [])
        langs_raw = self.cleaned_data.get("languages", "")
        if langs_raw:
            instance.languages_data = [{"name": l.strip()} for l in langs_raw.split(",") if l.strip()]
        edu_raw = self.cleaned_data.get("education_data")
        if isinstance(edu_raw, str):
            try:
                instance.education_data = json.loads(edu_raw) if edu_raw else []
            except (json.JSONDecodeError, TypeError):
                instance.education_data = []
        exp_raw = self.cleaned_data.get("experience_data")
        if isinstance(exp_raw, str):
            try:
                instance.experience_data = json.loads(exp_raw) if exp_raw else []
            except (json.JSONDecodeError, TypeError):
                instance.experience_data = []
        proj_raw = self.cleaned_data.get("projects_data")
        if isinstance(proj_raw, str):
            try:
                instance.projects_data = json.loads(proj_raw) if proj_raw else []
            except (json.JSONDecodeError, TypeError):
                instance.projects_data = []
        cert_raw = self.cleaned_data.get("certifications_data")
        if isinstance(cert_raw, str):
            try:
                instance.certifications_data = json.loads(cert_raw) if cert_raw else []
            except (json.JSONDecodeError, TypeError):
                instance.certifications_data = []
        if commit:
            instance.save()
        return instance


class ResumeTemplateForm(forms.ModelForm):
    class Meta:
        model = ResumeTemplate
        fields = ["name", "description", "template_file", "preview_image", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Template Name"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Description..."}),
            "template_file": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "preview_image": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_template_file(self):
        return validate_uploaded_file(
            self.cleaned_data.get("template_file"),
            allowed_extensions=RESUME_EXTENSIONS | {".html", ".htm"},
            max_size=10 * 1024 * 1024,
            label="Template file",
        )

    def clean_preview_image(self):
        return validate_image_upload(self.cleaned_data.get("preview_image"))
