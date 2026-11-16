"""
PythonAnywhere WSGI configuration for KSR CDC ERP.

Usage (PythonAnywhere Web tab -> WSGI configuration file):
1. Copy the contents of this file into the WSGI config editor shown by PythonAnywhere.
2. Replace USERNAME and adjust PROJECT_DIR/venv path if your layout differs.
3. Ensure a .env file exists in the project directory with production values.
4. Reload the web app after saving.
"""

import os
import sys
from pathlib import Path

# --- Adjust these paths for your PythonAnywhere account ---
USERNAME = "yourusername"
PROJECT_NAME = "ksr_cdc_erp"
PROJECT_DIR = Path(f"/home/{USERNAME}/{PROJECT_NAME}")

# Virtualenv site-packages (Python 3.13 example). Update if you use a different version/name.
VENV_SITE_PACKAGES = Path(
    f"/home/{USERNAME}/.virtualenvs/{PROJECT_NAME}-venv/lib/python3.13/site-packages"
)
if VENV_SITE_PACKAGES.exists():
    sys.path.insert(0, str(VENV_SITE_PACKAGES))

project_path = str(PROJECT_DIR)
if project_path not in sys.path:
    sys.path.insert(0, project_path)

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ksr_cdc_erp.settings")

# settings.py loads PROJECT_DIR/.env automatically. Only set env vars here if you
# cannot use a .env file (for example in restricted environments).
# os.environ.setdefault("DJANGO_SECRET_KEY", "set-a-real-secret-key")
# os.environ.setdefault("DEBUG", "False")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
