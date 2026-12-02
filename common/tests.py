import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from documents.models import Document, DocumentCategory
from notifications.models import NotificationTemplate


class PublicEndpointTests(TestCase):
    def test_health_endpoint_ok(self):
        response = self.client.get("/health/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json().get("status"), "ok")

    def test_login_page_loads(self):
        response = self.client.get("/accounts/login/")
        self.assertEqual(response.status_code, 200)


class AuthenticationRedirectTests(TestCase):
    def test_dashboard_requires_login(self):
        response = self.client.get("/dashboard/")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)

    def test_media_requires_login(self):
        response = self.client.get("/media/resumes/sample.pdf")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response.url)


class ProtectedMediaTests(TestCase):
    def setUp(self):
        self.media_root = tempfile.mkdtemp(prefix="ksr-test-media-")
        self.override = override_settings(MEDIA_ROOT=self.media_root)
        self.override.enable()
        self.addCleanup(self.override.disable)
        self.addCleanup(shutil.rmtree, self.media_root, True)

        User = get_user_model()
        self.owner = User.objects.create_user(
            email="owner@example.com",
            password="StrongPass123!",
            first_name="Owner",
            last_name="User",
            role="PLACEMENT_OFFICER",
        )
        self.other = User.objects.create_user(
            email="other@example.com",
            password="StrongPass123!",
            first_name="Other",
            last_name="User",
            role="STUDENT",
        )
        self.category = DocumentCategory.objects.create(name="Test Docs")
        upload = SimpleUploadedFile(
            "test.txt", b"confidential", content_type="text/plain"
        )
        self.document = Document.objects.create(
            title="Confidential Doc",
            category=self.category,
            file=upload,
            uploaded_by=self.owner,
            is_public=False,
        )

    def test_owner_can_access_private_document(self):
        self.client.force_login(self.owner)
        response = self.client.get(f"/media/{self.document.file.name}")
        self.assertEqual(response.status_code, 200)

    def test_other_user_cannot_access_private_document(self):
        self.client.force_login(self.other)
        response = self.client.get(f"/media/{self.document.file.name}")
        self.assertEqual(response.status_code, 403)

    def test_missing_media_returns_404(self):
        self.client.force_login(self.owner)
        response = self.client.get("/media/documents/2026/11/does-not-exist.pdf")
        self.assertEqual(response.status_code, 404)


class RouteSmokeTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_user(
            email="admin-smoke@example.com",
            password="StrongPass123!",
            first_name="Admin",
            last_name="Smoke",
            role="SUPER_ADMIN",
            is_staff=True,
            is_superuser=True,
        )

    def test_key_authenticated_routes_load(self):
        self.client.force_login(self.admin)
        paths = [
            "/dashboard/",
            "/accounts/profile/",
            "/students/",
            "/companies/",
            "/placements/",
            "/training/",
            "/internships/",
            "/interviews/",
            "/reports/",
            "/analytics/placement/",
            "/documents/",
        ]
        for path in paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertNotEqual(response.status_code, 404, f"{path} returned 404")
                self.assertIn(response.status_code, (200, 302))

    def test_notification_template_views(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("notifications:template_list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("notifications:template_create")).status_code, 200)

        response = self.client.post(
            reverse("notifications:template_create"),
            {
                "name": "Placement Alert",
                "template_type": "EMAIL",
                "subject": "Placement drive",
                "body_template": "Hello {user_name}",
                "is_active": "on",
            },
        )
        self.assertEqual(response.status_code, 302)
        template = NotificationTemplate.objects.get(name="Placement Alert")
        self.assertEqual(template.template_type, "EMAIL")

        self.assertEqual(
            self.client.get(reverse("notifications:template_edit", args=[template.pk])).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(reverse("notifications:template_delete", args=[template.pk])).status_code,
            200,
        )
        delete_response = self.client.post(
            reverse("notifications:template_delete", args=[template.pk])
        )
        self.assertEqual(delete_response.status_code, 302)
        self.assertFalse(NotificationTemplate.objects.filter(pk=template.pk).exists())

    def test_student_profile_redirects_for_non_student_users(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("students:student_profile"))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("dashboard:main"))
