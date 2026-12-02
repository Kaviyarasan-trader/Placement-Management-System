# PythonAnywhere Deployment Guide (KSR CDC ERP)

This guide targets a standard PythonAnywhere deployment of the existing Django project **without rebuilding it**. The project uses environment-driven settings, WhiteNoise for static fallback, and a protected `/media/` view for private student uploads.

## 1. Account compatibility (verify before starting)

- **Python version:** The project targets **Python 3.13** with **Django 5.2 LTS**. Confirm Python 3.13 is available on your PythonAnywhere plan; if not, use the newest supported 3.10+ version and recreate the virtualenv accordingly.
- **Database:** Default is **SQLite** (works on all plans, including free). **MySQL** requires a paid plan with MySQL access or an external MySQL server reachable from PythonAnywhere.
- **Static/media mapping:** All plans support static file mappings in the Web tab. Do **not** map `/media/` (uploads are private and served by Django after permission checks).
- **HTTPS:** PythonAnywhere provides HTTPS for `*.pythonanywhere.com`. Use `CSRF_TRUSTED_ORIGINS=https://<username>.pythonanywhere.com`.
- **Background workers/Celery/Redis:** Not required by this project.

## 2. Upload the code

From your local machine (after preparing git locally; do not include `.env`, `db.sqlite3`, `media/`, `.venv`, or `__pycache__`):

```bash
# On PythonAnywhere Bash console
cd ~
git clone https://github.com/<your-org>/<your-repo>.git ksr_cdc_erp
cd ksr_cdc_erp
```

Or upload a zip and extract it to `~/ksr_cdc_erp`.

## 3. Create virtualenv and install dependencies

```bash
cd ~/ksr_cdc_erp
mkvirtualenv --python=/usr/bin/python3.13 ksr_cdc_erp-venv
# or: python3.13 -m venv ~/.virtualenvs/ksr_cdc_erp-venv && workon ...
pip install --upgrade pip
pip install -r requirements.txt
# If using MySQL (paid/external DB): pip install -r requirements-mysql.txt
```

## 4. Configure environment variables (.env)

```bash
cp .env.example .env
nano .env   # or edit in the Files tab
```

Set at minimum:
- `DJANGO_SECRET_KEY` — generate a strong random value (e.g. `python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"`)
- `DEBUG=False`
- `ALLOWED_HOSTS=<username>.pythonanywhere.com`
- `CSRF_TRUSTED_ORIGINS=https://<username>.pythonanywhere.com`
- `SITE_URL=https://<username>.pythonanywhere.com` — used for absolute Open Graph/social-preview URLs
- `DB_ENGINE=sqlite` (default) or MySQL variables if applicable
- `TRUST_X_FORWARDED_PROTO=True`, `SECURE_SSL_REDIRECT=True`, `SESSION_COOKIE_SECURE=True`, `CSRF_COOKIE_SECURE=True`

The app reads `~/ksr_cdc_erp/.env` automatically via `settings.py`.

## 5. Database, migrations, and admin user

```bash
workon ksr_cdc_erp-venv
cd ~/ksr_cdc_erp
python manage.py migrate
python manage.py createsuperuser
# Optional (only for a fresh empty DB): python manage.py createsuperuser / seed data
```

If you are migrating an existing SQLite database, upload `db.sqlite3` securely (not via git) to `~/ksr_cdc_erp/db.sqlite3` and run `python manage.py migrate`.

## 6. Collect static files

```bash
python manage.py collectstatic --noinput
```

This populates `~/ksr_cdc_erp/staticfiles/`.

## 7. Web app configuration (PythonAnywhere Web tab)

1. **Add a new web app** → Manual configuration → Python 3.13.
2. **Source code:** `/home/<username>/ksr_cdc_erp`
3. **Working directory:** `/home/<username>/ksr_cdc_erp`
4. **Virtualenv:** `/home/<username>/.virtualenvs/ksr_cdc_erp-venv`
5. **WSGI configuration file:** open the link PythonAnywhere provides and replace its contents with `deploy/pythonanywhere_wsgi.py` from this repo (update `USERNAME`, paths, and Python version as needed).
6. **Static files mapping:**
   - URL: `/static/` → Directory: `/home/<username>/ksr_cdc_erp/staticfiles`
7. **Do NOT add a `/media/` mapping.** Media is served by Django at `/media/<path>` with authentication and role/ownership checks to protect resumes, offer letters, certificates, and documents.
8. Click **Reload**.

## 8. Post-deploy verification

- Visit `https://<username>.pythonanywhere.com/health/` — should return `{"status":"ok","database":"ok"}`.
- Log in with the superuser/admin account and verify dashboard, students, placements, uploads, and reports.
- Confirm a direct `/media/...` URL requires login and denies unauthorized users.
- Check the **Error log** and **Server log** in the Web tab for issues.

## 9. Updates / redeploy

```bash
workon ksr_cdc_erp-venv
cd ~/ksr_cdc_erp
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
# Then click Reload in the Web tab
```

## 10. Security and data privacy notes

- Never commit `.env`, `db.sqlite3`, `media/`, `.venv/`, or `__pycache__/`.
- Student records, resumes, and documents are private data; keep backups encrypted and access-controlled.
- Uploaded files are stored with restrictive permissions (`0640` files / `0750` dirs) and served only through permission checks.
- Enable HSTS (`SECURE_HSTS_SECONDS`) only after HTTPS is confirmed working.
- Review `python manage.py check --deploy` output with production env vars set.

## 11. Troubleshooting

- **DisallowedHost:** add your domain to `ALLOWED_HOSTS`.
- **CSRF verification failed:** set `CSRF_TRUSTED_ORIGINS` to `https://<your-domain>` and ensure HTTPS.
- **Static files missing:** run `collectstatic` and verify `/static/` mapping points to `staticfiles/`.
- **Media 403/404:** ensure no `/media/` static mapping exists; check file exists under `media/` and user has permission.
- **ImportError/mysqlclient:** install system libs on your environment if self-hosting; on PythonAnywhere use `pip install mysqlclient` in the venv (or stick with SQLite if MySQL unavailable).
- **500 errors:** inspect PythonAnywhere error log; temporarily set `DEBUG=True` only in a private test environment to diagnose, then revert.
