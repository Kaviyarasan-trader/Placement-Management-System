import json
import re
from urllib.parse import urlparse

from django import forms
from django.core.exceptions import ValidationError

from common.validators import (
    RESUME_EXTENSIONS,
    validate_image_upload,
    validate_uploaded_file,
)

from .document import (
    DEFAULT_SECTION_ORDER,
    normalize_hidden_sections,
    normalize_section_order,
)
from .models import Resume, ResumeTemplate

MAX_ITEMS = 20
MAX_SKILLS = 60
MAX_TEXT = 4000


def _clean_text(value, limit=300):
    if value is None:
        return ""
    return str(value).strip()[:limit]


def _clean_url(value):
    value = _clean_text(value, 800)
    if not value:
        return ""
    if any(ch in value for ch in ("\n", "\r", "\t", " ")):
        return ""
    if "://" in value:
        parsed = urlparse(value)
    else:
        # Reject scheme-like inputs such as "javascript:alert(1)" that omit "//".
        if ":" in value.split("/", 1)[0]:
            return ""
        parsed = urlparse("https://" + value.lstrip("/"))
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return ""
    return parsed.geturl()


def _clean_entries(raw, spec, max_items=MAX_ITEMS):
    """Keep only whitelisted, bounded string fields from user supplied JSON."""
    if isinstance(raw, dict):
        raw = [raw]
    if not isinstance(raw, list):
        return []
    cleaned = []
    for item in raw[:max_items]:
        if not isinstance(item, dict):
            continue
        entry = {}
        has_value = False
        for key, limit in spec.items():
            value = _clean_text(item.get(key), limit)
            entry[key] = value
            if value:
                has_value = True
        if has_value:
            cleaned.append(entry)
    return cleaned


class ResumeForm(forms.ModelForm):
    summary = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 4, "placeholder": "Brief professional summary or career objective..."}),
        label="Career Objective / Summary",
        max_length=MAX_TEXT,
    )
    technical_skills = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Python, Django, JavaScript, SQL..."}),
        label="Technical Skills",
        max_length=2000,
    )
    soft_skills = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Communication, Teamwork, Leadership..."}),
        label="Soft Skills",
        max_length=1200,
    )
    languages = forms.CharField(
        required=False,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g., English, Tamil, Hindi"}),
        label="Languages",
        max_length=800,
    )
    personal_name = forms.CharField(required=False, max_length=300, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Full name"}))
    personal_email = forms.EmailField(required=False, max_length=254, widget=forms.EmailInput(attrs={"class": "form-control", "placeholder": "Email address"}))
    personal_phone = forms.CharField(required=False, max_length=30, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Phone number"}))
    personal_address = forms.CharField(required=False, max_length=500, widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "City, State"}))
    personal_linkedin = forms.CharField(required=False, max_length=800, widget=forms.URLInput(attrs={"class": "form-control", "placeholder": "https://linkedin.com/in/..."}))
    personal_github = forms.CharField(required=False, max_length=800, widget=forms.URLInput(attrs={"class": "form-control", "placeholder": "https://github.com/..."}))
    personal_portfolio = forms.CharField(required=False, max_length=800, widget=forms.URLInput(attrs={"class": "form-control", "placeholder": "https://portfolio.example.com"}))
    activities = forms.CharField(
        required=False,
        widget=forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Clubs, sports, volunteering, community activities..."}),
        label="Activities & Involvement",
        max_length=MAX_TEXT,
    )
    section_order = forms.CharField(required=False, widget=forms.HiddenInput())
    hidden_sections = forms.CharField(required=False, widget=forms.HiddenInput())

    class Meta:
        model = Resume
        fields = [
            "template", "title", "personal_data", "objective",
            "education_data", "experience_data", "skills_data",
            "projects_data", "certifications_data", "languages_data",
            "achievements", "activities", "declaration",
            "section_order", "hidden_sections",
        ]
        widgets = {
            "template": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(attrs={"class": "form-control", "placeholder": "e.g., Software Developer Resume", "maxlength": 300}),
            "personal_data": forms.HiddenInput(),
            "objective": forms.HiddenInput(),
            "education_data": forms.HiddenInput(),
            "experience_data": forms.HiddenInput(),
            "skills_data": forms.HiddenInput(),
            "projects_data": forms.HiddenInput(),
            "certifications_data": forms.HiddenInput(),
            "languages_data": forms.HiddenInput(),
            "achievements": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Awards, hackathons, publications, leadership..."}),
            "declaration": forms.Textarea(attrs={"class": "form-control", "rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["template"].queryset = ResumeTemplate.objects.filter(is_active=True)
        self.fields["template"].required = False
        self.fields["template"].empty_label = "-- Select Template --"
        for name in [
            "personal_data", "education_data", "experience_data", "skills_data",
            "projects_data", "certifications_data", "languages_data",
            "achievements", "activities", "declaration", "title",
            "section_order", "hidden_sections",
        ]:
            self.fields[name].required = False

        if self.instance and self.instance.pk:
            order_initial = normalize_section_order(self.instance.section_order)
            hidden_initial = normalize_hidden_sections(self.instance.hidden_sections)
        else:
            order_initial = list(DEFAULT_SECTION_ORDER)
            hidden_initial = []
        self.fields["section_order"].initial = json.dumps(order_initial)
        self.fields["hidden_sections"].initial = json.dumps(hidden_initial)
        # ``model_to_dict`` puts Python lists into form.initial for JSONField
        # model fields; override them with JSON strings for the hidden inputs.
        self.initial["section_order"] = json.dumps(order_initial)
        self.initial["hidden_sections"] = json.dumps(hidden_initial)

        personal = {}
        if self.instance and self.instance.pk:
            personal = self.instance.personal_data if isinstance(self.instance.personal_data, dict) else {}
            self.fields["summary"].initial = self.instance.objective or ""
            skills = self.instance.skills_data or []
            tech, soft = [], []
            if isinstance(skills, list):
                for skill in skills:
                    if isinstance(skill, dict):
                        name = (skill.get("name") or "").strip()
                        if not name:
                            continue
                        (soft if skill.get("type") == "soft" else tech).append(name)
                    elif isinstance(skill, str) and skill.strip():
                        tech.append(skill.strip())
            self.fields["technical_skills"].initial = ", ".join(tech)
            self.fields["soft_skills"].initial = ", ".join(soft)
            langs = self.instance.languages_data or []
            lang_strs = []
            if isinstance(langs, list):
                for language in langs:
                    if isinstance(language, dict) and language.get("name"):
                        lang_strs.append(str(language.get("name")).strip())
                    elif isinstance(language, str) and language.strip():
                        lang_strs.append(language.strip())
            self.fields["languages"].initial = ", ".join([value for value in lang_strs if value])
        else:
            initial_personal = self.initial.get("personal_data")
            if isinstance(initial_personal, dict):
                personal = initial_personal
            if not self.fields["title"].initial:
                self.fields["title"].initial = "My Resume"
        for key in ["name", "email", "phone", "address", "linkedin", "github", "portfolio"]:
            if not self.fields[f"personal_{key}"].initial:
                self.fields[f"personal_{key}"].initial = personal.get(key, "")

    @staticmethod
    def _parse_json(raw, default):
        if isinstance(raw, (list, dict)):
            return raw
        if isinstance(raw, str):
            raw = raw.strip()
            if not raw:
                return default
            try:
                return json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                return default
        return default

    def clean_personal_phone(self):
        phone = (self.cleaned_data.get("personal_phone") or "").strip()
        if phone and not re.fullmatch(r"[0-9+\-()\s.]{6,30}", phone):
            raise ValidationError("Enter a valid phone number (digits, spaces, +, -, and parentheses only).")
        return phone

    def clean(self):
        cleaned = super().clean()
        cleaned["objective"] = (cleaned.get("summary") or "").strip()[:MAX_TEXT]
        cleaned["technical_skills"] = (cleaned.get("technical_skills") or "")[:2000]
        cleaned["soft_skills"] = (cleaned.get("soft_skills") or "")[:1200]
        cleaned["languages"] = (cleaned.get("languages") or "")[:800]

        skills = []
        seen = set()

        def add_skills(raw_value, kind):
            for part in re.split(r"[,\n;]+", raw_value or ""):
                name = _clean_text(part, 80)
                key = name.lower()
                if name and key not in seen and len(skills) < MAX_SKILLS:
                    seen.add(key)
                    skills.append({"name": name, "type": kind, "level": 80 if kind == "technical" else 75})

        add_skills(cleaned.get("technical_skills"), "technical")
        add_skills(cleaned.get("soft_skills"), "soft")
        cleaned["skills_data"] = skills

        languages = []
        lang_seen = set()
        for part in re.split(r"[,\n;]+", cleaned.get("languages") or ""):
            name = _clean_text(part, 80)
            key = name.lower()
            if name and key not in lang_seen and len(languages) < MAX_SKILLS:
                lang_seen.add(key)
                languages.append({"name": name, "proficiency": "Professional"})
        cleaned["languages_data"] = languages

        cleaned["personal_data"] = {
            "name": _clean_text(cleaned.get("personal_name"), 300),
            "email": _clean_text(cleaned.get("personal_email"), 254),
            "phone": _clean_text(cleaned.get("personal_phone"), 30),
            "address": _clean_text(cleaned.get("personal_address"), 500),
            "linkedin": _clean_url(cleaned.get("personal_linkedin")),
            "github": _clean_url(cleaned.get("personal_github")),
            "portfolio": _clean_url(cleaned.get("personal_portfolio")),
        }

        education_spec = {
            "institution": 300, "college": 300, "school": 300,
            "degree": 300, "program": 300, "course": 300,
            "specialization": 300, "branch": 300, "department": 300,
            "university": 300, "board": 300, "affiliation": 300,
            "start_year": 30, "end_year": 30, "year": 30,
            "cgpa": 30, "percentage": 30, "score": 30,
        }
        experience_spec = {
            "company": 300, "organization": 300, "employer": 300,
            "position": 300, "role": 300, "title": 300, "designation": 300,
            "location": 200, "city": 120,
            "start_date": 60, "end_date": 60,
            "description": MAX_TEXT, "details": MAX_TEXT, "summary": MAX_TEXT,
        }
        project_spec = {
            "title": 300, "name": 300, "project": 300,
            "start_date": 60, "end_date": 60,
            "description": MAX_TEXT, "details": MAX_TEXT, "summary": MAX_TEXT,
            "technologies": 500, "tech": 500, "stack": 500,
            "url": 800, "link": 800, "project_url": 800,
        }
        certification_spec = {
            "name": 300, "title": 300, "certification": 300,
            "organization": 300, "issuer": 300, "provider": 300, "org": 300,
            "date": 80, "issue_date": 80, "issued": 80,
            "expiry": 80, "expiry_date": 80, "valid_until": 80,
            "credential_id": 120, "credential": 120, "id": 120,
            "url": 800, "link": 800, "credential_url": 800,
        }

        cleaned["education_data"] = _clean_entries(
            self._parse_json(cleaned.get("education_data"), []), education_spec
        )
        cleaned["experience_data"] = _clean_entries(
            self._parse_json(cleaned.get("experience_data"), []), experience_spec
        )
        cleaned["projects_data"] = _clean_entries(
            self._parse_json(cleaned.get("projects_data"), []), project_spec
        )
        for entry in cleaned["projects_data"]:
            for key in ("url", "link", "project_url"):
                if key in entry:
                    entry[key] = _clean_url(entry[key])
        cleaned["certifications_data"] = _clean_entries(
            self._parse_json(cleaned.get("certifications_data"), []), certification_spec
        )
        for entry in cleaned["certifications_data"]:
            for key in ("url", "link", "credential_url"):
                if key in entry:
                    entry[key] = _clean_url(entry[key])

        cleaned["achievements"] = _clean_text(cleaned.get("achievements"), MAX_TEXT)
        cleaned["activities"] = _clean_text(cleaned.get("activities"), MAX_TEXT)
        cleaned["declaration"] = _clean_text(cleaned.get("declaration"), 1500)
        cleaned["title"] = _clean_text(cleaned.get("title"), 300)
        cleaned["section_order"] = normalize_section_order(
            self._parse_json(cleaned.get("section_order"), [])
        )
        cleaned["hidden_sections"] = normalize_hidden_sections(
            self._parse_json(cleaned.get("hidden_sections"), [])
        )
        return cleaned

    def save(self, commit=True):
        instance = super().save(commit=False)
        instance.objective = self.cleaned_data.get("objective", "")
        instance.skills_data = self.cleaned_data.get("skills_data", [])
        instance.languages_data = self.cleaned_data.get("languages_data", [])
        instance.personal_data = self.cleaned_data.get("personal_data", {})
        instance.education_data = self.cleaned_data.get("education_data", [])
        instance.experience_data = self.cleaned_data.get("experience_data", [])
        instance.projects_data = self.cleaned_data.get("projects_data", [])
        instance.certifications_data = self.cleaned_data.get("certifications_data", [])
        instance.achievements = self.cleaned_data.get("achievements", "")
        instance.activities = self.cleaned_data.get("activities", "")
        instance.declaration = self.cleaned_data.get("declaration", "")
        instance.section_order = self.cleaned_data.get(
            "section_order", list(DEFAULT_SECTION_ORDER)
        )
        instance.hidden_sections = self.cleaned_data.get("hidden_sections", [])
        if not (instance.title or "").strip():
            instance.title = "My Resume"
        if commit:
            instance.save()
        return instance


class ResumeTemplateForm(forms.ModelForm):
    class Meta:
        model = ResumeTemplate
        fields = ["name", "slug", "description", "template_file", "preview_image", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Template Name"}),
            "slug": forms.TextInput(attrs={"class": "form-control", "placeholder": "style-key"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Description..."}),
            "template_file": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "preview_image": forms.ClearableFileInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

    def clean_template_file(self):
        upload = self.cleaned_data.get("template_file")
        if not upload:
            return upload
        return validate_uploaded_file(
            upload,
            allowed_extensions=RESUME_EXTENSIONS | {".html", ".htm"},
            max_size=10 * 1024 * 1024,
            label="Template file",
        )

    def clean_preview_image(self):
        upload = self.cleaned_data.get("preview_image")
        if not upload:
            return upload
        return validate_image_upload(upload)
