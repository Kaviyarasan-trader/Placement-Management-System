"""Create or update the six read-only demo accounts.

Passwords are never stored in source control. Set one environment variable
per account, or run the command interactively to be prompted:

    DEMO_PASSWORD_SUPERUSER   -> demo_superuser
    DEMO_PASSWORD_PRINCIPAL   -> demo_principal
    DEMO_PASSWORD_PLACEMENT   -> demo_placement
    DEMO_PASSWORD_HOD         -> demo_hod
    DEMO_PASSWORD_ADVISOR     -> demo_advisor
    DEMO_PASSWORD_STUDENT     -> demo_student

Usage:
    python manage.py setup_demo_accounts            # env vars or prompts
    python manage.py setup_demo_accounts --noinput  # env vars only, no prompts
"""

import getpass
import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

User = get_user_model()

DEMO_DOMAIN = "demo.invalid"

# key, email-local-part, role, full name, env var, staff flag
ACCOUNTS = [
    ("superuser", "demo_superuser", "SUPER_ADMIN", "Demo Super Admin",
     "DEMO_PASSWORD_SUPERUSER", True),
    ("principal", "demo_principal", "PRINCIPAL", "Demo Principal",
     "DEMO_PASSWORD_PRINCIPAL", True),
    ("placement", "demo_placement", "PLACEMENT_OFFICER", "Demo Placement Officer",
     "DEMO_PASSWORD_PLACEMENT", True),
    ("hod", "demo_hod", "HOD", "Demo Head of Department",
     "DEMO_PASSWORD_HOD", True),
    ("advisor", "demo_advisor", "CLASS_ADVISOR", "Demo Class Advisor",
     "DEMO_PASSWORD_ADVISOR", True),
    ("student", "demo_student", "STUDENT", "Demo Student",
     "DEMO_PASSWORD_STUDENT", False),
]

STAFF_ROLES = {"SUPER_ADMIN", "PRINCIPAL", "PLACEMENT_OFFICER", "HOD", "CLASS_ADVISOR"}


class Command(BaseCommand):
    help = "Create or update the six read-only demo accounts (one per role)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--noinput",
            action="store_true",
            help="Never prompt; only use DEMO_PASSWORD_* environment variables.",
        )

    def _get_password(self, env_name, username, interactive):
        value = os.environ.get(env_name, "").strip()
        if value:
            return value
        if not interactive:
            raise CommandError(
                f"No password configured for {username}. "
                f"Set the {env_name} environment variable or run without --noinput."
            )
        while True:
            pw = getpass.getpass(f"Password for {username}: ")
            if len(pw) < 8:
                self.stderr.write("  Password must be at least 8 characters.")
                continue
            confirm = getpass.getpass("Confirm password: ")
            if pw != confirm:
                self.stderr.write("  Passwords did not match, try again.")
                continue
            return pw

    def handle(self, *args, **options):
        interactive = not options["noinput"]

        # Resolve all passwords first so a failure doesn't leave partial state.
        passwords = {}
        for _key, username, _role, _name, env_name, _staff in ACCOUNTS:
            passwords[username] = self._get_password(env_name, username, interactive)

        users = {}
        for _key, username, role, full_name, _env, staff_flag in ACCOUNTS:
            email = f"{username}@{DEMO_DOMAIN}"
            first, _, last = full_name.partition(" ")
            user, created = User.objects.update_or_create(
                email=email,
                defaults={
                    "first_name": first,
                    "last_name": last,
                    "role": role,
                    "is_active": True,
                    "is_demo": True,
                    "is_staff": staff_flag,
                    "is_superuser": False,
                },
            )
            user.set_password(passwords[username])
            user.save(update_fields=["password"])
            users[username] = user
            action = "created" if created else "updated"
            self.stdout.write(self.style.SUCCESS(f"  {action}: {username} ({role})"))

        self._ensure_profiles(users)
        self.stdout.write(self.style.SUCCESS("Demo accounts are ready."))

    def _ensure_profiles(self, users):
        from academics.models import Department, Section, Year
        from staff.models import StaffProfile
        from students.models import Student

        department = Department.objects.filter(is_active=True).first()
        year = Year.objects.filter(is_active=True).first() if hasattr(Year, "is_active") else Year.objects.first()

        # Staff profiles for the four staff-facing demo roles.
        for username in ("demo_principal", "demo_placement", "demo_hod", "demo_advisor"):
            user = users[username]
            employee_id = "DEMO-" + username.replace("demo_", "").upper()
            StaffProfile.objects.update_or_create(
                user=user,
                defaults={
                    "employee_id": employee_id,
                    "department": department,
                    "designation": user.get_role_display(),
                    "is_active": True,
                },
            )

        # A clearly-labelled demo section advised by the demo class advisor,
        # so the advisor dashboard has something real to show.
        demo_section = None
        if year is not None:
            advisor = users["demo_advisor"]
            demo_section, _ = Section.objects.update_or_create(
                year=year,
                name="DEMO",
                defaults={
                    "class_advisor": advisor,
                    "academic_year": getattr(year, "name", "") or "",
                    "is_active": True,
                },
            )

        # Sample (non-real) student record for the demo student login.
        student_user = users["demo_student"]
        Student.objects.update_or_create(
            user=student_user,
            defaults={
                "register_number": "DEMO2026",
                "roll_number": "DEMO-001",
                "department": department,
                "year": year,
                "section": demo_section,
                "gender": "O",
                "address_line1": "Demo Address",
                "city": "Demo City",
                "state": "Demo State",
                "is_active": True,
            },
        )
