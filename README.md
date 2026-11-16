# KSR CDC ERP — Career Development & Placement Management System

A Django-based ERP for managing students, academics, companies, placements, training, internships, resumes, documents, reports, and analytics for KSR College of Technology's Career Development Cell.

## Tech stack

- **Backend:** Python 3.10+ (recommended **Python 3.13**), Django **5.2 LTS**
- **Database:** SQLite (default, existing supported technology). Optional MySQL via environment configuration.
- **Frontend:** Django templates + Bootstrap 5 + Font Awesome + Chart.js (CDN), custom CSS/JS
- **Static files:** WhiteNoise fallback; direct `/static/` mapping recommended in production (e.g. PythonAnywhere)
- **File handling:** Pillow, openpyxl (imports), reportlab (resume PDF generation)

> No React, Vite, Node.js, or Vercel are used.

## Project structure

```
ksr_cdc_erp/
├── academics/          # Departments, courses, years, sections, academic years
├── accounts/           # Custom email-based user auth, roles, profiles
├── alumni/             # Alumni profiles and events
├── analytics/          # Placement and student analytics views
├── audit/              # Audit logging and middleware
├── common/             # Shared utils, validators, context processors, protected media, health check
├── companies/          # Company, HR, visits, documents, feedback
├── dashboard/          # Role-based dashboards
├── deploy/             # Deployment templates (PythonAnywhere WSGI)
├── docs/               # Deployment documentation
├── documents/          # Document management with access control
├── internships/        # Internships, applications, enrollments
├── interviews/         # Interview schedules and feedback
├── ksr_cdc_erp/       # Project settings, root URLs, WSGI/ASGI
├── media/              # User uploads (git-ignored; private data)
├── notifications/      # In-app notifications
├── placements/         # Drives, registrations, applications, results
├── reports/            # Reports and exports
├── resumes/            # Resume builder, templates, PDF generation
├── staff/              # Staff profiles and department assignments
├── static/             # Static assets (CSS/JS/images)
├── students/           # Student profiles, academics, skills, imports
├── templates/          # Django HTML templates
├── training/           # Training programs, sessions, attendance, enrollment
├── manage.py
├── requirements.txt
├── requirements-mysql.txt
├── .env.example
├── Dockerfile
├── docker-compose.yml
└── nginx.conf
```

## Local development setup

### Prerequisites
- Python 3.10+ (3.13 recommended)
- pip and virtualenv

### Steps

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux/macOS:
# source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env
# For local dev, set DEBUG=True and a dev DJANGO_SECRET_KEY in .env

# 4. Apply migrations
python manage.py migrate

# 5. Create an admin user
python manage.py createsuperuser

# 6. Run the development server
python manage.py runserver
```

Open http://127.0.0.1:8000/ (login) or http://127.0.0.1:8000/health/ (health check).

## Environment variables

See [`.env.example`](.env.example) for the full list. Key variables:

| Variable | Required | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | Yes (prod) | Strong random secret key. Required when `DEBUG=False`. |
| `DEBUG` | No (default `False`) | Set `True` only for local development. |
| `ALLOWED_HOSTS` | Yes (prod) | Comma-separated hostnames (e.g. `yourusername.pythonanywhere.com`). |
| `CSRF_TRUSTED_ORIGINS` | Yes (HTTPS prod) | Comma-separated origins with scheme (e.g. `https://yourusername.pythonanywhere.com`). |
| `DB_ENGINE` | No (default `sqlite`) | `sqlite` or `mysql`. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | If MySQL | MySQL connection settings. |
| `SQLITE_PATH` | No | Custom SQLite path (default `db.sqlite3` in project dir). |
| `TIME_ZONE` | No | Default `Asia/Kolkata`. |
| `TRUST_X_FORWARDED_PROTO` | Recommended (prod) | `True` behind PythonAnywhere/HTTPS proxy. |
| `SECURE_SSL_REDIRECT` | Recommended (prod) | Redirect HTTP to HTTPS. |
| `SESSION_COOKIE_SECURE` / `CSRF_COOKIE_SECURE` | Recommended (prod) | Secure cookies over HTTPS. |

## Database and migrations

```bash
python manage.py makemigrations --check --dry-run
python manage.py migrate
```

SQLite is the default and supported database. For MySQL, install `pip install -r requirements-mysql.txt`, set `DB_ENGINE=mysql` and DB credentials in `.env`, then run migrations.

## Static and media files

- `STATIC_URL=/static/`, collected to `staticfiles/` via `python manage.py collectstatic`.
- `MEDIA_URL=/media/`, stored in `media/`.
- **Media is protected:** `/media/<path>` is served by an authenticated, permission-checked Django view. Do **not** expose `media/` as a public static directory in production.
- Upload validation (type/size) is enforced in forms for resumes, documents, images, offer letters, training materials, and CSV imports.

## Running checks and tests

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
# With production env vars set:
# python manage.py check --deploy
```

## PythonAnywhere deployment

See **[docs/PYTHONANYWHERE_DEPLOYMENT.md](docs/PYTHONANYWHERE_DEPLOYMENT.md)** for exact step-by-step instructions, including:
- account compatibility checks (Python 3.13, SQLite/MySQL plan limits)
- virtualenv setup and dependency installation
- `.env` configuration
- migrations and `createsuperuser`
- `collectstatic`
- Web tab configuration (source, venv, WSGI, `/static/` mapping)
- **important:** do not map `/media/`
- verification and troubleshooting

A ready-to-adapt WSGI template is provided at [`deploy/pythonanywhere_wsgi.py`](deploy/pythonanywhere_wsgi.py).

## Docker (local/containerized)

Docker files are provided for local/container use. Configure secrets via environment variables (e.g. a local `.env` file passed to compose) and **never hardcode production credentials**.

```bash
docker compose up --build
```

Review and adjust `docker-compose.yml`, `Dockerfile`, and `nginx.conf` for your environment before using outside local development.

## Security and privacy

- Do not commit `.env`, `db.sqlite3`, `media/`, `.venv/`, or `__pycache__`.
- The database and uploaded files may contain private student records; handle backups and access carefully.
- Authentication uses a custom email-based user model with role-based permissions.
- Logout requires POST with CSRF protection.
- Production settings enforce secure cookies, host/CSRF validation, and security headers when configured via environment variables.

## License

Internal/educational use for KSR College of Technology (adjust as appropriate).
