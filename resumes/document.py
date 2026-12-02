"""Resume document rendering and PDF generation.

The same standalone HTML document is used by:

* the live preview in the resume builder (``resume_live_preview``),
* the saved-resume preview page (``resume_document``),
* the downloadable PDF (printed from that exact HTML).

Keeping a single HTML/CSS implementation is what guarantees WYSIWYG parity
between the on-screen preview and the PDF.  PDF generation prefers a headless
Chromium/Edge browser (identical rendering engine to the preview) and falls
back to a ReportLab layout when no browser is available.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from urllib.parse import urlparse

from django.template.loader import render_to_string

TEMPLATE_STYLE_KEYS = (
    "modern",
    "classic",
    "two_column",
    "elegant",
    "fresh",
    "executive",
    "minimal",
)

# Resume sections are stored as short keys so the order is portable across
# templates and versions.  ``experience`` intentionally covers both
# internships and work experience (the builder keeps one combined list).
SECTION_LABELS = {
    "summary": "Professional Summary",
    "education": "Education",
    "experience": "Internship / Experience",
    "projects": "Projects",
    "certifications": "Certifications",
    "skills": "Skills",
    "languages": "Languages",
    "achievements": "Achievements",
    "activities": "Activities",
    "declaration": "Declaration",
}

SECTION_HINTS = {
    "summary": "Short professional summary or career objective",
    "education": "Degrees, colleges and academic performance",
    "experience": "Internships, training and work experience",
    "projects": "Academic, personal and freelance projects",
    "certifications": "Courses, credentials and licences",
    "skills": "Technical and soft skills",
    "languages": "Spoken and written languages",
    "achievements": "Awards, hackathons and recognition",
    "activities": "Clubs, sports, volunteering and community work",
    "declaration": "Closing declaration statement",
}

DEFAULT_SECTION_ORDER = (
    "summary",
    "education",
    "experience",
    "projects",
    "certifications",
    "skills",
    "languages",
    "achievements",
    "activities",
    "declaration",
)

# These sections sit in the side panel of multi-column templates.  Single-flow
# templates render every enabled section in the exact order chosen.
SIDE_SECTION_KEYS = frozenset(
    {"skills", "languages", "achievements", "activities", "declaration"}
)
FLOW_LAYOUT_STYLES = frozenset({"classic", "fresh", "minimal"})

MAX_TEXT = 4000
MAX_FIELD = 300
MAX_ITEMS = 20
MAX_SKILLS = 60

# Browser discovery ---------------------------------------------------------
BROWSER_CANDIDATES = (
    os.environ.get("RESUME_PDF_BROWSER", ""),
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/usr/bin/microsoft-edge",
    "/usr/bin/microsoft-edge-stable",
    "/snap/bin/chromium",
)


def _browser_executable():
    for candidate in BROWSER_CANDIDATES:
        if not candidate:
            continue
        candidate_path = Path(candidate)
        if candidate_path.is_file():
            return str(candidate_path)
    for name in ("google-chrome", "chromium", "chromium-browser", "microsoft-edge", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    return ""


def _text(value, limit=MAX_TEXT):
    if value is None:
        return ""
    if isinstance(value, (dict, list, tuple)):
        return ""
    return str(value).strip()[:limit]


def _url(value):
    raw = _text(value, 800)
    if not raw:
        return ""
    if any(ch in raw for ch in ("\n", "\r", "\t", " ")):
        # URLs never contain whitespace; treat the whole value as invalid.
        return ""
    if "://" in raw:
        parsed = urlparse(raw)
    else:
        # Reject scheme-like inputs such as "javascript:alert(1)" that omit "//".
        if ":" in raw.split("/", 1)[0]:
            return ""
        parsed = urlparse(f"https://{raw.lstrip('/')}")
    if parsed.scheme.lower() not in ("http", "https"):
        return ""
    if not parsed.netloc:
        return ""
    return parsed.geturl()


def _as_items(raw):
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        return [raw] if raw else []
    return []


def _first(item, *keys):
    for key in keys:
        value = item.get(key)
        if value not in (None, ""):
            return value
    return ""


def _period(start, end, fallback=""):
    start = _text(start, 60)
    end = _text(end, 60)
    if start and end:
        return f"{start} – {end}"
    if start:
        return f"{start} – Present"
    if end:
        return end
    return _text(fallback, 60)


def _score_label(item):
    cgpa = _text(_first(item, "cgpa", "gpa"), 40)
    percentage = _text(_first(item, "percentage", "score", "marks"), 40)
    if cgpa:
        return f"CGPA: {cgpa}"
    if percentage:
        if "%" in percentage or "cgpa" in percentage.lower():
            return percentage
        return f"{percentage}%"
    return ""


def _section_key_list(raw):
    """Accept a list or a JSON/comma separated string of section keys."""
    if isinstance(raw, (list, tuple)):
        values = list(raw)
    elif isinstance(raw, str):
        value = raw.strip()
        if not value:
            return []
        try:
            parsed = json.loads(value)
        except (TypeError, ValueError):
            parsed = [part.strip() for part in value.split(",")]
        values = list(parsed) if isinstance(parsed, (list, tuple)) else []
    else:
        values = []
    return values


def normalize_section_order(raw):
    """Return every known section exactly once, honouring the saved order.

    Unknown keys are ignored.  Sections missing from an older/partial order are
    appended in the default order so a newly added section never disappears.
    """
    order = []
    for item in _section_key_list(raw):
        key = _text(item, 60).lower()
        if key in SECTION_LABELS and key not in order:
            order.append(key)
    for key in DEFAULT_SECTION_ORDER:
        if key not in order:
            order.append(key)
    return order


def normalize_hidden_sections(raw):
    hidden = []
    for item in _section_key_list(raw):
        key = _text(item, 60).lower()
        if key in SECTION_LABELS and key not in hidden:
            hidden.append(key)
    return hidden


def builder_section_rows(section_order=None, hidden_sections=None):
    """Rows for the builder's drag-and-drop section manager."""
    order = normalize_section_order(section_order)
    hidden = set(normalize_hidden_sections(hidden_sections))
    return [
        {
            "key": key,
            "label": SECTION_LABELS[key],
            "hint": SECTION_HINTS[key],
            "enabled": key not in hidden,
        }
        for key in order
    ]


# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

def normalize_education(raw):
    entries = []
    for item in _as_items(raw)[:MAX_ITEMS]:
        if isinstance(item, str):
            item = {"institution": item}
        if not isinstance(item, dict):
            continue
        institution = _text(_first(item, "institution", "college", "school", "institute"), MAX_FIELD)
        degree = _text(_first(item, "degree", "program", "programme", "course"), MAX_FIELD)
        specialization = _text(_first(item, "specialization", "branch", "stream", "department"), MAX_FIELD)
        university = _text(_first(item, "university", "board", "affiliation"), MAX_FIELD)
        start = _first(item, "start_year", "start", "from_year", "from")
        end = _first(item, "end_year", "end", "to_year", "to", "year", "passing_year")
        if not any([institution, degree, specialization, university, start, end, _score_label(item)]):
            continue
        subtitle_parts = []
        if institution:
            subtitle_parts.append(institution)
        if university and university.lower() != institution.lower():
            subtitle_parts.append(university)
        period = _period(start, end)
        titles = degree or institution or "Education"
        if not period and not degree and end:
            period = _text(end, 60)
        entries.append(
            {
                "title": titles,
                "specialization": specialization,
                "subtitle": " · ".join(subtitle_parts),
                "period": period,
                "score": _score_label(item),
            }
        )
    return entries


def normalize_experience(raw):
    entries = []
    for item in _as_items(raw)[:MAX_ITEMS]:
        if isinstance(item, str):
            item = {"description": item}
        if not isinstance(item, dict):
            continue
        position = _text(_first(item, "position", "role", "title", "designation"), MAX_FIELD)
        company = _text(_first(item, "company", "organization", "employer", "institution"), MAX_FIELD)
        location = _text(_first(item, "location", "city", "place"), MAX_FIELD)
        description = _text(_first(item, "description", "details", "summary", "responsibilities"))
        period = _period(item.get("start_date") or item.get("start"), item.get("end_date") or item.get("end"))
        if not any([position, company, description, period]):
            continue
        title = position or company or "Experience"
        subtitle_parts = []
        if company and company != title:
            subtitle_parts.append(company)
        if location:
            subtitle_parts.append(location)
        entries.append(
            {
                "title": title,
                "subtitle": " · ".join(subtitle_parts),
                "period": period,
                "description": description,
            }
        )
    return entries


def normalize_projects(raw):
    entries = []
    for item in _as_items(raw)[:MAX_ITEMS]:
        if isinstance(item, str):
            item = {"title": item}
        if not isinstance(item, dict):
            continue
        title = _text(_first(item, "title", "name", "project"), MAX_FIELD)
        description = _text(_first(item, "description", "details", "summary"))
        tech = item.get("technologies") or item.get("tech") or item.get("stack")
        if isinstance(tech, (list, tuple)):
            tech = ", ".join(_text(t, 80) for t in tech if _text(t, 80))
        tech = _text(tech, MAX_FIELD)
        url = _url(_first(item, "url", "link", "project_url"))
        period = _period(item.get("start_date") or item.get("start"), item.get("end_date") or item.get("end"))
        if not any([title, description, tech, url, period]):
            continue
        entries.append(
            {
                "title": title or "Project",
                "period": period,
                "technologies": tech,
                "description": description,
                "url": url,
            }
        )
    return entries


def normalize_certifications(raw):
    entries = []
    for item in _as_items(raw)[:MAX_ITEMS]:
        if isinstance(item, str):
            item = {"name": item}
        if not isinstance(item, dict):
            continue
        name = _text(_first(item, "name", "title", "certification"), MAX_FIELD)
        organization = _text(_first(item, "organization", "issuer", "provider", "org"), MAX_FIELD)
        date = _text(_first(item, "date", "issue_date", "issued"), 80)
        expiry = _text(_first(item, "expiry", "expiry_date", "valid_until"), 80)
        credential_id = _text(_first(item, "credential_id", "credential", "id"), 120)
        url = _url(_first(item, "url", "link", "credential_url"))
        if not any([name, organization, date, expiry, credential_id, url]):
            continue
        meta = []
        if organization:
            meta.append(organization)
        if date:
            meta.append(date)
        if expiry:
            meta.append(f"Expires {expiry}")
        if credential_id:
            meta.append(f"ID: {credential_id}")
        entries.append(
            {
                "title": name or "Certification",
                "subtitle": " · ".join(meta),
                "url": url,
            }
        )
    return entries


def normalize_skills(raw):
    technical, soft, other = [], [], []
    seen = set()

    def add(bucket, value):
        value = _text(value, 80)
        key = value.lower()
        if value and key not in seen:
            seen.add(key)
            bucket.append(value)

    for item in _as_items(raw)[:MAX_SKILLS]:
        if isinstance(item, dict):
            name = _first(item, "name", "skill", "title")
            kind = _text(item.get("type"), 20).lower()
            if kind == "soft":
                add(soft, name)
            elif kind in ("technical", "tech", ""):
                add(technical, name)
            else:
                add(other, name)
        else:
            add(technical, item)
    return {"technical": technical, "soft": soft, "other": other}


def normalize_languages(raw):
    languages = []
    for item in _as_items(raw)[:MAX_SKILLS]:
        if isinstance(item, dict):
            name = _text(_first(item, "name", "language"), 80)
            proficiency = _text(_first(item, "proficiency", "level"), 60)
            if name:
                languages.append(
                    {"name": name, "proficiency": proficiency}
                )
        else:
            name = _text(item, 80)
            if name:
                languages.append({"name": name, "proficiency": ""})
    return languages


def normalize_personal(raw, student=None):
    raw = raw if isinstance(raw, dict) else {}
    defaults = student_defaults(student)
    personal = {}
    for key in ("name", "email", "phone", "address", "linkedin", "github", "portfolio"):
        value = _text(raw.get(key), MAX_FIELD if key not in ("address",) else 500)
        personal[key] = value or defaults.get(key, "")
    personal["linkedin"] = _url(personal["linkedin"])
    personal["github"] = _url(personal["github"])
    personal["portfolio"] = _url(personal["portfolio"])
    return personal


def student_defaults(student):
    if not student:
        return {}
    user = getattr(student, "user", None)
    address_parts = [
        _text(getattr(student, "address_line1", ""), 120),
        _text(getattr(student, "city", ""), 80),
        _text(getattr(student, "state", ""), 80),
    ]
    address = ", ".join(part for part in address_parts if part)
    linkedin = ""
    profile = getattr(user, "profile", None) if user else None
    if profile is not None:
        linkedin = _text(getattr(profile, "linkedin_url", ""), 500)
    return {
        "name": _text(user.get_full_name(), MAX_FIELD) if user else "",
        "email": _text(getattr(user, "email", "") or getattr(student, "email", ""), MAX_FIELD),
        "phone": _text(getattr(student, "phone", "") or getattr(user, "phone", ""), 60),
        "address": address,
        "linkedin": _url(linkedin),
        "github": "",
        "portfolio": "",
    }


def student_meta(student):
    if not student:
        return {}
    department = getattr(student, "department", None)
    course = getattr(student, "course", None)
    year = getattr(student, "year", None)
    cgpa = None
    try:
        cgpa = student.cgpa
    except Exception:
        cgpa = None
    if not cgpa:
        cgpa = getattr(student, "ug_cgpa", None)
    degree = _text(getattr(course, "degree", ""), MAX_FIELD) or _text(getattr(course, "name", ""), MAX_FIELD)
    return {
        "department": _text(getattr(department, "name", ""), MAX_FIELD),
        "degree": degree,
        "course": _text(getattr(course, "name", ""), MAX_FIELD),
        "university": _text(getattr(course, "affiliated_university", ""), MAX_FIELD),
        "academic_year": _text(getattr(year, "name", ""), MAX_FIELD),
        "register_number": _text(getattr(student, "register_number", ""), 60),
        "cgpa": _text(cgpa, 40) if cgpa else "",
    }


def student_education_initial(student):
    """Education entry pre-filled from official ERP records (never invented)."""
    meta = student_meta(student)
    if not any(meta.get(key) for key in ("degree", "department", "university", "academic_year", "cgpa")):
        return []
    entry = {
        "institution": "",
        "degree": meta.get("degree", ""),
        "specialization": meta.get("department", ""),
        "university": meta.get("university", ""),
        "start_year": "",
        "end_year": "",
        "cgpa": meta.get("cgpa", ""),
    }
    if meta.get("academic_year"):
        entry["year"] = meta["academic_year"]
    return [entry] if any(value for key, value in entry.items() if key != "institution") else []


# ---------------------------------------------------------------------------
# Context building
# ---------------------------------------------------------------------------

def _build_context(student, data, style_key):
    style_key = style_key if style_key in TEMPLATE_STYLE_KEYS else "modern"
    personal = normalize_personal(data.get("personal"), student)
    meta = student_meta(student)
    meta_headline_parts = []
    if meta.get("degree"):
        meta_headline_parts.append(meta["degree"])
    if meta.get("department") and meta["department"].lower() not in meta.get("degree", "").lower():
        meta_headline_parts.append(meta["department"])
    header_meta = []
    if meta.get("academic_year"):
        header_meta.append(meta["academic_year"])
    if meta.get("register_number"):
        header_meta.append(f"Reg. No. {meta['register_number']}")

    links = []
    for key, label in (("linkedin", "LinkedIn"), ("github", "GitHub"), ("portfolio", "Portfolio")):
        if personal.get(key):
            links.append({"label": label, "url": personal[key]})

    skills = normalize_skills(data.get("skills"))
    languages = normalize_languages(data.get("languages"))
    education = normalize_education(data.get("education"))
    experience = normalize_experience(data.get("experience"))
    projects = normalize_projects(data.get("projects"))
    certifications = normalize_certifications(data.get("certifications"))
    objective = _text(data.get("objective"))
    achievements = _text(data.get("achievements"))
    activities = _text(data.get("activities"))
    declaration = _text(data.get("declaration"))
    section_order = normalize_section_order(data.get("section_order"))
    hidden_sections = normalize_hidden_sections(data.get("hidden_sections"))

    has_sections = {
        "summary": bool(objective),
        "education": bool(education),
        "experience": bool(experience),
        "projects": bool(projects),
        "certifications": bool(certifications),
        "skills": bool(skills["technical"] or skills["soft"] or skills["other"]),
        "languages": bool(languages),
        "achievements": bool(achievements),
        "activities": bool(activities),
        "declaration": bool(declaration),
    }
    enabled_sections = [
        key
        for key in section_order
        if key not in hidden_sections and has_sections.get(key)
    ]
    main_sections = [key for key in enabled_sections if key not in SIDE_SECTION_KEYS]
    side_sections = [key for key in enabled_sections if key in SIDE_SECTION_KEYS]
    # Multi-column templates keep their layout, preserving the student's
    # relative order inside each column.  When only one column would have
    # content (or the template is single-flow) every section renders in one
    # column in the exact selected order.
    columns_layout = (
        style_key not in FLOW_LAYOUT_STYLES
        and bool(main_sections)
        and bool(side_sections)
    )
    if not columns_layout:
        main_sections = enabled_sections
        side_sections = []

    context = {
        "style_key": style_key,
        "template_label": dict(
            (key, label)
            for key, label in (
                ("modern", "Modern Professional"),
                ("classic", "Classic Minimal"),
                ("two_column", "Professional Two-Column"),
                ("elegant", "Elegant Corporate"),
                ("fresh", "Fresh Graduate"),
                ("executive", "Executive Sidebar"),
                ("minimal", "Minimal Clean"),
            )
        ).get(style_key, "Modern Professional"),
        "personal": personal,
        "meta": meta,
        "headline": " · ".join(meta_headline_parts),
        "header_meta": header_meta,
        "links": links,
        "objective": objective,
        "education": education,
        "experience": experience,
        "projects": projects,
        "certifications": certifications,
        "skills": skills,
        "languages": languages,
        "achievements": achievements,
        "activities": activities,
        "declaration": declaration,
        "title": _text(data.get("title"), 300) or "Resume",
        "has_skills": has_sections["skills"],
        "section_order": section_order,
        "hidden_sections": [
            key for key in section_order if key in hidden_sections
        ],
        "enabled_sections": enabled_sections,
        "main_sections": main_sections,
        "side_sections": side_sections,
        "columns_layout": columns_layout,
        "has_side": bool(side_sections),
        "has_sections": has_sections,
        "section_labels": SECTION_LABELS,
    }
    context.update(
        {
            "has_objective": has_sections["summary"],
            "has_education": has_sections["education"],
            "has_experience": has_sections["experience"],
            "has_projects": has_sections["projects"],
            "has_certifications": has_sections["certifications"],
            "has_languages": has_sections["languages"],
            "has_achievements": has_sections["achievements"],
            "has_activities": has_sections["activities"],
            "has_declaration": has_sections["declaration"],
        }
    )
    return context


def context_from_resume(resume, style_key=None):
    if style_key not in TEMPLATE_STYLE_KEYS:
        style_key = resume.template.style_key if resume.template else "modern"
    data = {
        "personal": resume.personal_data if isinstance(resume.personal_data, dict) else {},
        "objective": resume.objective,
        "education": resume.education_list,
        "experience": resume.experience_data,
        "skills": resume.skills_data,
        "projects": resume.projects_data,
        "certifications": resume.certifications_data,
        "languages": resume.languages_data,
        "achievements": resume.achievements,
        "activities": resume.activities,
        "declaration": resume.declaration,
        "section_order": resume.section_order,
        "hidden_sections": resume.hidden_sections,
        "title": resume.title,
    }
    return _build_context(getattr(resume, "student", None), data, style_key)


def _json_list(raw):
    if isinstance(raw, (list, dict)):
        return raw
    return raw


def context_from_post(student, post, style_key=None):
    """Build a preview context from raw builder form data (unsaved edits)."""
    data = {
        "personal": {
            "name": post.get("personal_name", ""),
            "email": post.get("personal_email", ""),
            "phone": post.get("personal_phone", ""),
            "address": post.get("personal_address", ""),
            "linkedin": post.get("personal_linkedin", ""),
            "github": post.get("personal_github", ""),
            "portfolio": post.get("personal_portfolio", ""),
        },
        "objective": post.get("summary", ""),
        "education": _json_list(post.get("education_data", [])),
        "experience": _json_list(post.get("experience_data", [])),
        "projects": _json_list(post.get("projects_data", [])),
        "certifications": _json_list(post.get("certifications_data", [])),
        "skills": _json_list(post.get("skills_data", [])),
        "languages": _json_list(post.get("languages_data", [])),
        "achievements": post.get("achievements", ""),
        "activities": post.get("activities", ""),
        "declaration": post.get("declaration", ""),
        "section_order": post.get("section_order", []),
        "hidden_sections": post.get("hidden_sections", []),
        "title": post.get("title", ""),
    }

    # The builder stores entry collections as JSON strings in hidden inputs.
    for key in (
        "education",
        "experience",
        "projects",
        "certifications",
        "skills",
        "languages",
        "section_order",
        "hidden_sections",
    ):
        value = data.get(key)
        if isinstance(value, str):
            try:
                value = json.loads(value) if value.strip() else []
            except (TypeError, ValueError):
                value = []
        data[key] = value

    # Visible comma-separated skill fields take precedence over hidden JSON
    # (the hidden field is only synced on submit / preview requests).
    technical = [part.strip() for part in str(post.get("technical_skills", "")).split(",") if part.strip()]
    soft = [part.strip() for part in str(post.get("soft_skills", "")).split(",") if part.strip()]
    if technical or soft:
        data["skills"] = [{"name": name, "type": "technical"} for name in technical] + [
            {"name": name, "type": "soft"} for name in soft
        ]
    languages_raw = post.get("languages", "")
    if languages_raw:
        data["languages"] = [part.strip() for part in str(languages_raw).split(",") if part.strip()]

    return _build_context(student, data, style_key)


# ---------------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------------

def render_document(context):
    return render_to_string("resumes/resume_document.html", context)


def render_resume_html(resume, style_key=None):
    return render_document(context_from_resume(resume, style_key))


# ---------------------------------------------------------------------------
# PDF generation
# ---------------------------------------------------------------------------

def _print_with_browser(html):
    executable = _browser_executable()
    if not executable:
        return None

    workdir = tempfile.mkdtemp(prefix="ksr-resume-")
    html_path = Path(workdir) / "resume.html"
    pdf_path = Path(workdir) / "resume.pdf"
    profile_dir = Path(workdir) / "profile"
    html_path.write_text(html, encoding="utf-8")

    base_args = [
        executable,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--disable-dev-shm-usage",
        "--no-first-run",
        "--no-default-browser-check",
        "--disable-extensions",
        "--disable-background-networking",
        "--run-all-compositor-stages-before-draw",
        "--virtual-time-budget=4000",
        "--no-pdf-header-footer",
        "--print-to-pdf-no-header",
        f"--user-data-dir={profile_dir}",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    creationflags = 0
    if os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

    try:
        subprocess.run(
            base_args,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=90,
            check=False,
            creationflags=creationflags,
        )
        if pdf_path.exists() and pdf_path.stat().st_size > 800:
            return pdf_path.read_bytes()
    except Exception:
        pass

    # Older Chromium/Edge builds only support the legacy headless flag.
    legacy_args = [arg for arg in base_args if arg != "--headless=new"]
    legacy_args.insert(1, "--headless")
    try:
        subprocess.run(
            legacy_args,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=90,
            check=False,
            creationflags=creationflags,
        )
        if pdf_path.exists() and pdf_path.stat().st_size > 800:
            return pdf_path.read_bytes()
    except Exception:
        pass
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
    return None


def _reportlab_pdf(context):
    """Portable fallback used when no Chromium-based browser is installed."""
    import io

    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        HRFlowable,
        KeepTogether,
        Paragraph,
        SimpleDocTemplate,
        Spacer,
    )

    palette = {
        "modern": ("#1f6feb", "#0f172a", "#475569"),
        "classic": ("#111827", "#111827", "#4b5563"),
        "two_column": ("#0f766e", "#134e4a", "#475569"),
        "elegant": ("#7c3aed", "#3b0764", "#6b7280"),
        "fresh": ("#059669", "#064e3b", "#4b5563"),
        "executive": ("#0f172a", "#0f172a", "#475569"),
        "minimal": ("#111827", "#111827", "#6b7280"),
    }.get(context["style_key"], ("#1f6feb", "#0f172a", "#475569"))
    accent, head, muted = (colors.HexColor(value) for value in palette)
    centered = context["style_key"] in ("classic", "elegant")
    align = TA_CENTER if centered else TA_LEFT

    s_name = ParagraphStyle("name", fontName="Helvetica-Bold", fontSize=23, leading=27, textColor=head, alignment=align, spaceAfter=4)
    s_contact = ParagraphStyle("contact", fontName="Helvetica", fontSize=9, leading=12, textColor=muted, alignment=align, spaceAfter=8)
    s_section = ParagraphStyle("section", fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=accent, spaceBefore=9, spaceAfter=3)
    s_item = ParagraphStyle("item", fontName="Helvetica-Bold", fontSize=9.8, leading=12.5, textColor=head, spaceAfter=1)
    s_meta = ParagraphStyle("meta", fontName="Helvetica", fontSize=8.6, leading=11, textColor=muted, spaceAfter=2)
    s_body = ParagraphStyle("body", fontName="Helvetica", fontSize=9.2, leading=12.4, textColor=colors.HexColor("#222222"), spaceAfter=2)

    def esc(value):
        from html import escape

        return escape(str(value or "")).replace("\n", "<br/>")

    def para(value, style):
        return Paragraph(esc(value) or "&nbsp;", style)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        title=context.get("title") or "Resume",
    )
    story = []
    story.append(para(context["personal"].get("name") or "Resume", s_name))
    contact = [context["personal"].get(key) for key in ("email", "phone", "address")]
    contact.extend(link["url"] for link in context["links"])
    story.append(para(" | ".join(value for value in contact if value), s_contact))
    if centered:
        story.append(HRFlowable(width="50%", thickness=2, color=accent, spaceBefore=0, spaceAfter=6))
    else:
        story.append(HRFlowable(width="100%", thickness=1.2, color=accent, spaceBefore=0, spaceAfter=4))

    def section(title):
        story.append(Paragraph(esc(title).upper(), s_section))
        story.append(HRFlowable(width="100%", thickness=0.6, color=accent, spaceBefore=0, spaceAfter=3))

    def add_summary():
        section("Professional Summary")
        story.append(para(context["objective"], s_body))

    def add_education():
        section("Education")
        for item in context["education"]:
            block = [para(item["title"] + (f" in {item['specialization']}" if item["specialization"] else ""), s_item)]
            meta = " | ".join(value for value in (item["subtitle"], item["period"], item["score"]) if value)
            if meta:
                block.append(para(meta, s_meta))
            story.append(KeepTogether(block))
            story.append(Spacer(1, 3))

    def add_experience():
        section("Experience / Internships")
        for item in context["experience"]:
            block = [para(item["title"], s_item)]
            meta = " | ".join(value for value in (item["subtitle"], item["period"]) if value)
            if meta:
                block.append(para(meta, s_meta))
            story.append(KeepTogether(block))
            if item["description"]:
                story.append(para(item["description"], s_body))
            story.append(Spacer(1, 3))

    def add_projects():
        section("Projects")
        for item in context["projects"]:
            block = [para(item["title"] + (f" ({item['period']})" if item["period"] else ""), s_item)]
            if item["technologies"]:
                block.append(para(f"Technologies: {item['technologies']}", s_meta))
            story.append(KeepTogether(block))
            if item["description"]:
                story.append(para(item["description"], s_body))
            if item["url"]:
                story.append(para(item["url"], s_meta))
            story.append(Spacer(1, 3))

    def add_certifications():
        section("Certifications")
        for item in context["certifications"]:
            block = [para(item["title"], s_item)]
            if item["subtitle"]:
                block.append(para(item["subtitle"], s_meta))
            story.append(KeepTogether(block))

    def add_skills():
        section("Skills")
        skills = context["skills"]
        parts = []
        if skills["technical"]:
            parts.append("<b>Technical:</b> " + esc(", ".join(skills["technical"])))
        if skills["soft"]:
            parts.append("<b>Soft Skills:</b> " + esc(", ".join(skills["soft"])))
        if skills["other"]:
            parts.append(esc(", ".join(skills["other"])))
        if parts:
            story.append(Paragraph("<br/>".join(parts), s_body))

    def add_languages():
        section("Languages")
        story.append(para(", ".join(item["name"] for item in context["languages"]), s_body))

    def add_achievements():
        section("Achievements")
        story.append(para(context["achievements"], s_body))

    def add_activities():
        section("Activities")
        story.append(para(context["activities"], s_body))

    def add_declaration():
        section("Declaration")
        story.append(para(context["declaration"], s_body))

    renderers = {
        "summary": add_summary,
        "education": add_education,
        "experience": add_experience,
        "projects": add_projects,
        "certifications": add_certifications,
        "skills": add_skills,
        "languages": add_languages,
        "achievements": add_achievements,
        "activities": add_activities,
        "declaration": add_declaration,
    }
    enabled = context.get("enabled_sections")
    if enabled is None:
        flag_for = {
            "summary": "has_objective",
            "education": "has_education",
            "experience": "has_experience",
            "projects": "has_projects",
            "certifications": "has_certifications",
            "skills": "has_skills",
            "languages": "has_languages",
            "achievements": "has_achievements",
            "activities": "has_activities",
            "declaration": "has_declaration",
        }
        enabled = [
            key for key in DEFAULT_SECTION_ORDER
            if context.get(flag_for[key])
        ]
    for key in enabled:
        renderer = renderers.get(key)
        if renderer:
            renderer()

    doc.build(story)
    data = buf.getvalue()
    buf.close()
    return data or None


def html_to_pdf(html, context=None):
    pdf = _print_with_browser(html)
    if pdf:
        return pdf
    if context is not None:
        try:
            return _reportlab_pdf(context)
        except Exception:
            return None
    return None


def render_resume_pdf(resume):
    context = context_from_resume(resume)
    html = render_document(context)
    return html_to_pdf(html, context)
