# KSR CDC ERP — Career Development & Placement Management System

A Django-based ERP for the Career Development Cell at KSR College of Technology. It brings student records, academics, companies, placement drives, training, internships, interviews, resumes, documents, notifications, reports, and analytics into one role-based system.

## Overview

The application is designed around the day-to-day work of a placement cell:

- Students maintain their profile, academic details, skills, projects, certifications, and resumes.
- Staff and placement officers manage companies, drives, eligibility, applications, results, training, internships, and interviews.
- HODs, class advisors, principals, and administrators get role-specific dashboards and access to the records they need.
- Sensitive student data and uploaded files are protected by authentication and permission checks.

## Features

### Role-based access and dashboards

- Email-based login with six roles: Super Admin, Principal, Placement Officer, HOD, Class Advisor, and Student.
- Separate dashboards and permitted actions for each role.
- User profiles, role management, and activity logging.
- Audit logging of important actions.

### Academics and students

- Academic years, departments, courses, years, sections, semesters, and placement configuration.
- Student profiles with personal, academic, and placement details.
- Semester marks, arrears, skills, projects, certifications, languages, and placement history.
- Student search, import from CSV or Excel, and CSV export.
- Role-scoped access to student records.

### Companies and placements

- Company records with HR contacts, documents, and visits.
- Placement drives with eligibility criteria, registrations, and eligible-student generation.
- Applications, results, bulk result updates, and student placement history.
- Student view of registered drives and placement outcomes.

### Training, internships, and interviews

- Training categories, programs, sessions, enrollments, and attendance.
- Internship listings, applications, and enrollments.
- Interview rounds, schedules, results, bulk scheduling, and mock interviews.
- Student interview history.

### Resume Builder

A built-in resume builder that uses the student's ERP data and produces a downloadable PDF.

- **8-step wizard:** Personal, Education, Skills, Projects, Experience, Certifications & Achievements, Template, and Preview & Download.
- **ERP autofill:** name, email, phone, address, LinkedIn, and an education entry are pre-filled from the student's ERP profile where available.
- **7 templates:** Modern Professional, Classic Minimal, Professional Two-Column, Elegant Corporate, Fresh Graduate, Executive Sidebar, and Minimal Clean.
- **Live preview:** the resume updates while the student edits and changes templates.
- **Saved preview:** a full preview page for any saved resume.
- **PDF download:** generated from the same resume document used by the preview. A headless Edge/Chrome browser is used when available, with a ReportLab fallback.
- **Custom section order and visibility:** sections can be reordered by drag-and-drop or with move up/down controls. Hidden sections keep their data and position and can be shown again later.
- **Flexible layouts:** single-flow templates follow the selected order exactly; multi-column templates keep the relative order within each column and fall back to a single column when needed.
- **ATS score:** an ATS-style score for the saved resume.
- **Resume management:** create, edit, rename, duplicate, delete, set a primary resume, and store version snapshots.
- **Approval workflow:** placement staff can approve or reject resumes, with approval details recorded.

The resume document is rendered from a single shared template, so the live preview, saved preview, and PDF stay consistent.

### Documents and notifications

- Document categories, uploads, and per-document access control.
- In-app notifications with read/unread state, bulk sending, and reusable notification templates.

### Reports and analytics

- Report dashboard with student, department, placement, NAAC, and NIRF reports.
- CSV exports for student and placement data.
- Placement analytics by department and student analytics.

## Roles

| Role | Main responsibilities |
|---|---|
| Super Admin | Full system administration, user and academic setup, all modules |
| Principal | Institutional overview through the principal dashboard |
| Placement Officer | Companies, drives, applications, results, resumes, reports, and related activities |
| HOD | Department-level oversight through the HOD dashboard |
| Class Advisor | Class-level student oversight through the class advisor dashboard |
| Student | Own profile, academic records, placements, training, internships, interviews, and resumes |

## Technology stack

- **Backend:** Python 3.10+ (Python 3.13 recommended and used in Docker), Django 5.2 LTS
- **Database:** SQLite by default; optional MySQL 8
- **Frontend:** Django templates, Bootstrap 5, Font Awesome, Chart.js, and custom CSS/JS
- **File handling:** Pillow for images, openpyxl for spreadsheet imports, ReportLab for the resume PDF fallback
- **Static files:** WhiteNoise, with `collectstatic` output in `staticfiles/`
- **Application server:** Gunicorn in Docker
- **Container setup:** Docker, Docker Compose, MySQL, and Nginx
- **API foundation:** Django REST Framework is configured with authenticated, session-protected defaults

No React, Vite, Node.js, or Vercel build step is used.

## Project structure

```text
ksr_cdc_erp/
├── academics/        # Academic years, departments, courses, years, sections, semesters
├── accounts/         # Custom email-based user model, roles, profiles, authentication
├── analytics/        # Placement and student analytics
├── audit/            # Audit logging and middleware
├── common/           # Shared utilities, validators, context processors, protected media, health check
├── companies/        # Companies, HR contacts, documents, visits, feedback
├── dashboard/        # Role-based dashboards
├── deploy/           # PythonAnywhere WSGI template
├── docs/             # Deployment documentation
├── documents/        # Document management and access control
├── internships/      # Internships, applications, enrollments, attendance
├── interviews/       # Interview rounds, schedules, results, mock interviews
├── ksr_cdc_erp/      # Project settings, root URLs, WSGI and ASGI entry points
├── media/            # Private user uploads (git-ignored)
├── notifications/    # In-app notifications and templates
├── placements/       # Drives, eligibility, registrations, applications, results
├── reports/          # Reports and CSV exports
├── resumes/          # Resume builder, templates, section ordering, ATS score, PDF generation
├── staff/            # Staff profiles and department assignments
├── static/           # Source CSS, JS, images, and vendor assets
├── staticfiles/      # Collected static files (git-ignored)
├── students/         # Student profiles, academic records, skills, projects, imports
├── templates/        # Django HTML templates
├── training/         # Training programs, sessions, enrollments, attendance, evaluations
├── manage.py
├── requirements.txt
├── requirements-mysql.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── nginx.conf
└── README.md
```

## Local development setup

### Prerequisites

- Python 3.10 or newer (3.13 recommended)
- pip
- A virtual environment tool (the standard `venv` module is sufficient)

### Steps

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

```bash
# 2. Install dependencies
pip install -r requirements.txt

# 3. Create the local environment file
# Windows PowerShell:
Copy-Item .env.example .env
# Linux/macOS:
# cp .env.example .env

# 4. Edit .env for local development
# Set DEBUG=True and provide a development DJANGO_SECRET_KEY.
# Keep ALLOWED_HOSTS including localhost and 127.0.0.1.

# 5. Apply migrations
python manage.py migrate

# 6. Create an administrator account
python manage.py createsuperuser

# 7. Start the development server
python manage.py runserver
```

Open:

- `http://127.0.0.1:8000/` — redirects to the login page or dashboard
- `http://127.0.0.1:8000/health/` — health check

## Environment variables

See [`.env.example`](.env.example) for the complete list. The main variables are:

| Variable | Required | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | Yes in production | Strong random secret. Required when `DEBUG=False`. |
| `DEBUG` | No (default `False`) | Set `True` only for local development. |
| `ALLOWED_HOSTS` | Yes in production | Comma-separated hostnames. |
| `CSRF_TRUSTED_ORIGINS` | Yes for HTTPS production | Comma-separated origins including the scheme. |
| `TIME_ZONE` | No | Defaults to `Asia/Kolkata`. |
| `DB_ENGINE` | No (default `sqlite`) | `sqlite` or `mysql`. |
| `SQLITE_PATH` | No | Custom SQLite path. Defaults to `db.sqlite3`. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | If MySQL | MySQL connection settings. |
| `TRUST_X_FORWARDED_PROTO` | Recommended behind HTTPS proxies | Trust the forwarded protocol header. |
| `SECURE_SSL_REDIRECT` | Recommended in production | Redirect HTTP requests to HTTPS. |
| `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE` | Recommended in production | Send cookies over HTTPS only. |
| `SECURE_HSTS_SECONDS` | Optional | Enable HSTS after HTTPS is confirmed working. |
| `LOG_LEVEL` | No | Logging level, default `INFO`. |

## Database and migrations

SQLite is the default and works without extra setup. The database file is created in the project root as `db.sqlite3`.

```bash
python manage.py makemigrations --check --dry-run
python manage.py migrate
```

To use MySQL instead:

```bash
pip install -r requirements-mysql.txt
```

Then set `DB_ENGINE=mysql` and the MySQL connection values in `.env`, and run `python manage.py migrate`.

## Static and media files

```bash
python manage.py collectstatic
```

- `STATIC_URL` is `/static/`; collected files go to `staticfiles/`.
- `MEDIA_URL` is `/media/`; uploads are stored in `media/`.
- Uploaded files are private. `/media/<path>` is served by an authenticated, permission-checked Django view.
- In production, do not expose `media/` as a public directory or map `/media/` in the web server configuration.
- Upload type and size validation is applied to resumes, documents, images, offer letters, training materials, and student import files.

## Running checks and tests

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

With production environment variables configured, you can also run:

```bash
python manage.py check --deploy
```

## Docker

The Compose setup runs Django with Gunicorn behind Nginx and configures MySQL 8.

Required values must be provided in `.env` or the shell environment, including `DJANGO_SECRET_KEY`, `MYSQL_ROOT_PASSWORD`, `MYSQL_PASSWORD`, and `DB_PASSWORD`. Review the defaults in `docker-compose.yml`, `Dockerfile`, and `nginx.conf` before using this outside local development.

The Dockerfile installs `requirements.txt`. Because the Compose file uses MySQL, the image also needs the MySQL driver. Enable the commented `requirements-mysql.txt` install line in the `Dockerfile`, or build an image that includes it.

```bash
docker compose up --build -d
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
docker compose exec web python manage.py collectstatic --noinput
```

The application is available at `http://localhost/` through Nginx. The web container itself listens on port `8000`.

## Deployment

See [docs/PYTHONANYWHERE_DEPLOYMENT.md](docs/PYTHONANYWHERE_DEPLOYMENT.md) for a step-by-step PythonAnywhere deployment guide covering:

- account and Python version compatibility
- virtual environment and dependency installation
- `.env` configuration
- migrations and administrator creation
- `collectstatic`
- Web tab, WSGI, and static file configuration
- why `/media/` must not be mapped publicly
- verification and troubleshooting

A ready-to-adapt WSGI template is available at [deploy/pythonanywhere_wsgi.py](deploy/pythonanywhere_wsgi.py).

## Security and privacy

- Do not commit `.env`, `db.sqlite3`, `media/`, `.venv/`, `staticfiles/`, or `__pycache__`.
- The database and uploads can contain private student information. Protect backups and limit access.
- Authentication uses a custom email-based user model with role-based permissions.
- Logout requires a POST request with CSRF protection.
- Production security settings support HTTPS redirects, secure cookies, allowed hosts, trusted CSRF origins, and HSTS.
- Uploaded files are served through an authenticated view rather than a public media directory.

## License

Internal and educational use for KSR College of Technology. Adjust the license as appropriate for your organization.
