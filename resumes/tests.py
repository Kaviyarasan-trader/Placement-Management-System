import json
import re
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from academics.models import Course, Department, Year
from students.models import Student

from .document import (
    DEFAULT_SECTION_ORDER,
    FLOW_LAYOUT_STYLES,
    SIDE_SECTION_KEYS,
    TEMPLATE_STYLE_KEYS,
    builder_section_rows,
    context_from_post,
    context_from_resume,
    normalize_hidden_sections,
    normalize_personal,
    normalize_section_order,
    render_document,
    render_resume_html,
    student_defaults,
    student_education_initial,
    student_meta,
)
from .models import Resume, ResumeTemplate
from .views import _ensure_builtin_templates

User = get_user_model()


class ResumeTestBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        _ensure_builtin_templates()
        cls.department = Department.objects.create(name="Computer Science", code="CSE-TEST")
        cls.course = Course.objects.create(
            department=cls.department,
            name="B.Tech Computer Science",
            code="BTECH-CSE-TEST",
            degree="BTech",
            affiliated_university="Test University",
        )
        cls.year = Year.objects.create(course=cls.course, year_number=3, name="III Year")

        cls.user = User.objects.create_user(
            email="student@example.com",
            password="TestPass123!",
            first_name="Arun",
            last_name="Kumar",
            role="STUDENT",
        )
        cls.student = Student.objects.create(
            user=cls.user,
            register_number="TEST001",
            department=cls.department,
            course=cls.course,
            year=cls.year,
            phone="9876543210",
            city="Chennai",
            state="Tamil Nadu",
            ug_cgpa="8.50",
        )

        cls.other_user = User.objects.create_user(
            email="other@example.com",
            password="TestPass123!",
            first_name="Other",
            last_name="Student",
            role="STUDENT",
        )
        cls.other_student = Student.objects.create(
            user=cls.other_user,
            register_number="TEST002",
            department=cls.department,
            course=cls.course,
            year=cls.year,
            phone="9123456780",
            ug_cgpa="7.10",
        )

        cls.staff = User.objects.create_user(
            email="officer@example.com",
            password="TestPass123!",
            first_name="Placement",
            last_name="Officer",
            role="PLACEMENT_OFFICER",
            is_staff=True,
        )
        cls.modern = ResumeTemplate.objects.get(slug="modern")

    def resume_payload(self, **overrides):
        data = {
            "template": str(self.modern.pk),
            "title": "Software Developer Resume",
            "personal_name": "Arun Kumar",
            "personal_email": "arun@example.com",
            "personal_phone": "9876543210",
            "personal_address": "Chennai, Tamil Nadu",
            "personal_linkedin": "https://linkedin.com/in/arunkumar",
            "personal_github": "https://github.com/arunkumar",
            "personal_portfolio": "https://arun.dev",
            "summary": "Final year computer science student passionate about building reliable web applications.",
            "technical_skills": "Python, Django, JavaScript, SQL",
            "soft_skills": "Communication, Teamwork",
            "languages": "English, Tamil",
            "education_data": json.dumps(
                [
                    {
                        "institution": "KSR College of Technology",
                        "degree": "B.Tech Computer Science",
                        "specialization": "Computer Science",
                        "university": "Test University",
                        "start_year": "2022",
                        "end_year": "2026",
                        "cgpa": "8.5",
                    }
                ]
            ),
            "experience_data": json.dumps(
                [
                    {
                        "company": "Acme Software",
                        "position": "Software Engineering Intern",
                        "location": "Chennai",
                        "start_date": "06/2024",
                        "end_date": "08/2024",
                        "description": "Built internal dashboards and automated reports.",
                    }
                ]
            ),
            "skills_data": json.dumps([]),
            "projects_data": json.dumps(
                [
                    {
                        "title": "Placement Portal",
                        "start_date": "01/2024",
                        "end_date": "04/2024",
                        "technologies": "Django, Bootstrap, SQLite",
                        "url": "https://github.com/arunkumar/portal",
                        "description": "A resume and placement management portal used by 500+ students.",
                    }
                ]
            ),
            "certifications_data": json.dumps(
                [{"name": "Python Essentials", "organization": "Cisco", "date": "03/2024"}]
            ),
            "languages_data": json.dumps([]),
            "achievements": "Won first place in a college hackathon in 2024.",
            "declaration": "I hereby declare that the information above is true.",
            "current_step": "8",
            "student_id": str(self.student.pk),
            "save_mode": "final",
        }
        data.update(overrides)
        return data

    def create_resume(self, **overrides):
        payload = self.resume_payload(**overrides)
        self.client.force_login(self.user)
        response = self.client.post(reverse("resumes:resume_create"), payload)
        self.assertIn(response.status_code, (302, 200))
        return Resume.objects.filter(student=self.student).order_by("-pk").first()


class ResumeDocumentTests(ResumeTestBase):
    def test_autofill_helpers_use_official_records(self):
        defaults = student_defaults(self.student)
        self.assertEqual(defaults["name"], "Arun Kumar")
        self.assertEqual(defaults["email"], "student@example.com")
        self.assertEqual(defaults["phone"], "9876543210")
        self.assertEqual(defaults["address"], "Chennai, Tamil Nadu")

        meta = student_meta(self.student)
        self.assertEqual(meta["degree"], "BTech")
        self.assertEqual(meta["department"], "Computer Science")
        self.assertEqual(meta["university"], "Test University")
        self.assertEqual(meta["academic_year"], "III Year")
        self.assertEqual(meta["register_number"], "TEST001")
        self.assertEqual(meta["cgpa"], "8.50")

        education = student_education_initial(self.student)
        self.assertEqual(len(education), 1)
        self.assertEqual(education[0]["specialization"], "Computer Science")
        # The institution is never invented.
        self.assertEqual(education[0]["institution"], "")

    def test_normalize_personal_falls_back_to_profile(self):
        result = normalize_personal({"name": "", "email": ""}, self.student)
        self.assertEqual(result["name"], "Arun Kumar")
        self.assertEqual(result["email"], "student@example.com")
        # Invalid URL schemes are discarded.
        self.assertEqual(normalize_personal({"linkedin": "javascript:alert(1)"}, self.student)["linkedin"], "")

    def test_all_seven_templates_render_distinct_documents(self):
        resume = self.create_resume()
        self.assertIsNotNone(resume)
        self.client.force_login(self.user)
        for slug in TEMPLATE_STYLE_KEYS:
            template = ResumeTemplate.objects.get(slug=slug)
            resume.template = template
            resume.save(update_fields=["template", "updated_at"])
            response = self.client.get(reverse("resumes:resume_document", args=[resume.pk]))
            self.assertEqual(response.status_code, 200)
            html = response.content.decode("utf-8")
            self.assertIn(f"tpl-{slug}", html)
            self.assertIn("Arun Kumar", html)
            self.assertIn("B.Tech Computer Science", html)
            self.assertIn("Placement Portal", html)
            self.assertEqual(response["Cache-Control"], "no-store")
            # Same-origin framing is required for the live preview iframe.
            self.assertEqual(response.get("X-Frame-Options"), "SAMEORIGIN")

    def test_two_column_document_contains_sidebar(self):
        resume = self.create_resume()
        resume.template = ResumeTemplate.objects.get(slug="two_column")
        resume.save(update_fields=["template", "updated_at"])
        context = context_from_resume(resume)
        html = render_document(context)
        self.assertIn('class="side-col"', html)
        self.assertIn("tpl-two_column", html)
        self.assertIn("Technical", html)

    def test_live_preview_uses_same_document_template(self):
        self.client.force_login(self.user)
        classic = ResumeTemplate.objects.get(slug="classic")
        response = self.client.post(
            reverse("resumes:resume_live_preview"),
            {
                "template": str(classic.pk),
                "personal_name": "Live Preview Name",
                "personal_email": "live@example.com",
                "summary": "Preview summary text.",
                "technical_skills": "Python, SQL",
                "education_data": json.dumps(
                    [{"institution": "Live College", "degree": "B.Sc", "end_year": "2026"}]
                ),
                "current_step": "1",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/html; charset=utf-8")
        html = response.content.decode("utf-8")
        self.assertIn("tpl-classic", html)
        self.assertIn("Live Preview Name", html)
        self.assertIn("Live College", html)

    def test_context_from_post_prefers_visible_skill_fields(self):
        context = context_from_post(
            self.student,
            {
                "personal_name": "Post Name",
                "technical_skills": "Go, Rust",
                "soft_skills": "Leadership",
                "skills_data": json.dumps([{"name": "Ignored", "type": "technical"}]),
            },
            "modern",
        )
        self.assertIn("Go", context["skills"]["technical"])
        self.assertIn("Rust", context["skills"]["technical"])
        self.assertIn("Leadership", context["skills"]["soft"])
        self.assertNotIn("Ignored", context["skills"]["technical"])


class ResumeSectionOrderTests(ResumeTestBase):
    custom_order = [
        "projects",
        "skills",
        "education",
        "summary",
        "experience",
        "certifications",
        "languages",
        "achievements",
        "activities",
        "declaration",
    ]

    def test_normalisation_keeps_custom_order_and_appends_new_sections(self):
        order = normalize_section_order(["projects", "skills", "projects", "unknown"])
        self.assertEqual(order[:2], ["projects", "skills"])
        self.assertEqual(len(order), len(DEFAULT_SECTION_ORDER))
        self.assertEqual(set(order), set(DEFAULT_SECTION_ORDER))
        self.assertEqual(
            normalize_hidden_sections('["skills", "skills", "unknown"]'),
            ["skills"],
        )
        rows = builder_section_rows(["projects"], ["projects"])
        self.assertEqual(rows[0]["key"], "projects")
        self.assertFalse(rows[0]["enabled"])
        self.assertEqual(len(rows), len(DEFAULT_SECTION_ORDER))

    def test_custom_order_hidden_sections_and_activities_are_persisted(self):
        resume = self.create_resume(
            section_order=json.dumps(self.custom_order),
            hidden_sections=json.dumps(["achievements"]),
            activities="NSS volunteer and coding club coordinator.",
        )
        self.assertIsNotNone(resume)
        self.assertEqual(resume.section_order, self.custom_order)
        self.assertEqual(resume.hidden_sections, ["achievements"])
        self.assertEqual(resume.activities, "NSS volunteer and coding club coordinator.")

        self.client.force_login(self.user)
        response = self.client.get(reverse("resumes:resume_edit", args=[resume.pk]))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn('id="sectionOrderList"', html)
        self.assertIn("Section Order &amp; Visibility", html)
        self.assertIn('class="rb-sec-row is-hidden" data-section="achievements"', html)
        list_html = html.split('id="sectionOrderList"', 1)[1]
        self.assertLess(
            list_html.index('data-section="projects"'),
            list_html.index('data-section="skills"'),
        )
        self.assertLess(
            list_html.index('data-section="skills"'),
            list_html.index('data-section="education"'),
        )

    def test_builder_exposes_drag_handles_and_accessible_move_controls(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("resumes:resume_create"))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertIn("rb-sec-handle", html)
        self.assertIn('draggable="true"', html)
        self.assertIn('data-move="up"', html)
        self.assertIn('data-move="down"', html)
        self.assertIn('name="section_order"', html)
        self.assertIn('name="hidden_sections"', html)
        self.assertIn('class="form-check-input rb-sec-toggle"', html)

    def test_single_flow_document_follows_exact_custom_order(self):
        resume = self.create_resume(
            section_order=json.dumps(self.custom_order),
            activities="Coding club and NSS activities.",
        )
        resume.template = ResumeTemplate.objects.get(slug="classic")
        resume.save(update_fields=["template", "updated_at"])
        html = render_resume_html(resume)
        positions = [
            html.index('data-section="projects"'),
            html.index('data-section="skills"'),
            html.index('data-section="education"'),
            html.index('data-section="summary"'),
        ]
        self.assertEqual(positions, sorted(positions))
        self.assertNotIn('class="side-col"', html)
        self.assertIn("Coding club and NSS activities.", html)

    def test_two_column_document_preserves_relative_order_in_each_column(self):
        order = [
            "education",
            "summary",
            "projects",
            "skills",
            "languages",
            "achievements",
            "experience",
            "certifications",
            "activities",
            "declaration",
        ]
        resume = self.create_resume(section_order=json.dumps(order))
        html = render_resume_html(resume)
        self.assertIn('class="side-col"', html)
        main = html.split('<main class="main-col">', 1)[1].split("</main>", 1)[0]
        side = html.split('<aside class="side-col">', 1)[1].split("</aside>", 1)[0]
        self.assertLess(main.index('data-section="education"'), main.index('data-section="summary"'))
        self.assertLess(main.index('data-section="summary"'), main.index('data-section="projects"'))
        self.assertLess(main.index('data-section="projects"'), main.index('data-section="experience"'))
        self.assertLess(side.index('data-section="skills"'), side.index('data-section="languages"'))
        self.assertLess(side.index('data-section="languages"'), side.index('data-section="achievements"'))
        self.assertLess(side.index('data-section="achievements"'), side.index('data-section="declaration"'))

    def test_every_template_renders_the_selected_order(self):
        resume = self.create_resume(
            section_order=json.dumps(self.custom_order),
            hidden_sections=json.dumps(["activities"]),
            activities="NSS volunteer and coding club coordinator.",
        )
        self.assertEqual(resume.activities, "NSS volunteer and coding club coordinator.")
        enabled = [key for key in self.custom_order if key != "activities"]
        main_keys = [key for key in enabled if key not in SIDE_SECTION_KEYS]
        side_keys = [key for key in enabled if key in SIDE_SECTION_KEYS]

        def keys(html):
            return re.findall(r'data-section="([a-z_]+)"', html)

        for slug in TEMPLATE_STYLE_KEYS:
            with self.subTest(template=slug):
                resume.template = ResumeTemplate.objects.get(slug=slug)
                resume.save(update_fields=["template", "updated_at"])
                html = render_resume_html(resume)
                self.assertNotIn('data-section="activities"', html)
                self.assertNotIn("NSS volunteer", html)
                if slug in FLOW_LAYOUT_STYLES:
                    self.assertNotIn('class="side-col"', html)
                    self.assertEqual(keys(html), enabled)
                else:
                    self.assertIn('class="side-col"', html)
                    main = html.split('<main class="main-col">', 1)[1].split("</main>", 1)[0]
                    side = html.split('<aside class="side-col">', 1)[1].split("</aside>", 1)[0]
                    self.assertEqual(keys(main), main_keys)
                    self.assertEqual(keys(side), side_keys)
                self.assertEqual(keys(html), main_keys + side_keys if slug not in FLOW_LAYOUT_STYLES else enabled)

    def test_hidden_sections_are_not_rendered_but_data_is_kept(self):
        resume = self.create_resume(
            section_order=json.dumps(self.custom_order),
            hidden_sections=json.dumps(["projects", "skills"]),
        )
        self.assertEqual(len(resume.projects_data), 1)
        self.assertTrue(resume.skills_data)
        html = render_resume_html(resume)
        self.assertNotIn('data-section="projects"', html)
        self.assertNotIn("Placement Portal", html)
        self.assertNotIn('data-section="skills"', html)
        self.assertIn('data-section="education"', html)

    def test_sidebar_is_removed_when_all_side_sections_are_hidden(self):
        resume = self.create_resume(
            section_order=json.dumps(self.custom_order),
            hidden_sections=json.dumps(
                ["skills", "languages", "achievements", "activities", "declaration"]
            ),
        )
        html = render_resume_html(resume)
        self.assertIn("no-side", html)
        self.assertNotIn('class="side-col"', html)

    def test_changing_template_does_not_reset_section_order(self):
        resume = self.create_resume(
            section_order=json.dumps(self.custom_order),
            hidden_sections=json.dumps(["activities"]),
        )
        classic = ResumeTemplate.objects.get(slug="classic")
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("resumes:resume_preview", args=[resume.pk]),
            {"template_id": str(classic.pk)},
        )
        self.assertEqual(response.status_code, 302)
        resume.refresh_from_db()
        self.assertEqual(resume.template, classic)
        self.assertEqual(resume.section_order, self.custom_order)
        self.assertEqual(resume.hidden_sections, ["activities"])

    def test_live_preview_uses_posted_order_and_hidden_sections(self):
        classic = ResumeTemplate.objects.get(slug="classic")
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("resumes:resume_live_preview"),
            {
                "template": str(classic.pk),
                "personal_name": "Ordered Preview",
                "summary": "Hidden summary text.",
                "technical_skills": "Python, Django",
                "education_data": json.dumps(
                    [{"institution": "Ordered College", "degree": "B.Sc"}]
                ),
                "projects_data": json.dumps([{"title": "Ordered Project"}]),
                "section_order": json.dumps(
                    ["skills", "projects", "education", "summary", "declaration"]
                ),
                "hidden_sections": json.dumps(["summary"]),
            },
        )
        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")
        self.assertNotIn("Hidden summary text.", html)
        positions = [
            html.index('data-section="skills"'),
            html.index('data-section="projects"'),
            html.index('data-section="education"'),
        ]
        self.assertEqual(positions, sorted(positions))

    def test_downloaded_pdf_uses_the_same_ordered_document(self):
        resume = self.create_resume(
            section_order=json.dumps(self.custom_order),
            hidden_sections=json.dumps(["summary"]),
        )
        resume.template = ResumeTemplate.objects.get(slug="classic")
        resume.save(update_fields=["template", "updated_at"])
        self.client.force_login(self.user)
        with mock.patch(
            "resumes.views.html_to_pdf", return_value=b"%PDF-1.4 ordered"
        ) as mocked:
            response = self.client.get(
                reverse("resumes:resume_download_pdf", args=[resume.pk])
            )
        self.assertEqual(response.status_code, 200)
        html = mocked.call_args[0][0]
        self.assertLess(
            html.index('data-section="projects"'),
            html.index('data-section="skills"'),
        )
        self.assertLess(
            html.index('data-section="skills"'),
            html.index('data-section="education"'),
        )
        self.assertNotIn('data-section="summary"', html)

    def test_duplicate_copies_section_configuration(self):
        resume = self.create_resume(
            section_order=json.dumps(self.custom_order),
            hidden_sections=json.dumps(["languages"]),
            activities="Volunteer work.",
        )
        self.client.force_login(self.user)
        self.client.post(reverse("resumes:resume_duplicate", args=[resume.pk]))
        duplicate = Resume.objects.filter(student=self.student).exclude(pk=resume.pk).get()
        self.assertEqual(duplicate.section_order, resume.section_order)
        self.assertEqual(duplicate.hidden_sections, resume.hidden_sections)
        self.assertEqual(duplicate.activities, resume.activities)

    def test_context_from_post_parses_section_configuration(self):
        context = context_from_post(
            self.student,
            {
                "section_order": json.dumps(["projects", "skills"]),
                "hidden_sections": json.dumps(["skills"]),
                "activities": "Sports and volunteering.",
            },
            "modern",
        )
        self.assertEqual(context["section_order"][:2], ["projects", "skills"])
        self.assertIn("skills", context["hidden_sections"])
        self.assertTrue(context["has_activities"])
        self.assertIn("activities", context["enabled_sections"])


class ResumeCreateEditTests(ResumeTestBase):
    def test_builder_page_autofills_profile(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("resumes:resume_create"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Resume Builder")
        self.assertContains(response, "Arun Kumar")
        self.assertContains(response, "student@example.com")
        self.assertContains(response, "Reload profile data")

    def test_create_resume_persists_all_sections(self):
        resume = self.create_resume()
        self.assertIsNotNone(resume)
        self.assertEqual(resume.student, self.student)
        self.assertEqual(resume.title, "Software Developer Resume")
        self.assertEqual(resume.template, self.modern)
        self.assertTrue(resume.is_primary)
        self.assertEqual(resume.personal_data["name"], "Arun Kumar")
        self.assertEqual(len(resume.education_list), 1)
        self.assertEqual(len(resume.experience_data), 1)
        self.assertEqual(len(resume.projects_data), 1)
        self.assertEqual(len(resume.certifications_data), 1)
        names = {skill["name"] for skill in resume.skills_data}
        self.assertEqual(names, {"Python", "Django", "JavaScript", "SQL", "Communication", "Teamwork"})
        self.assertEqual([lang["name"] for lang in resume.languages_data], ["English", "Tamil"])

    def test_create_draft_redirects_back_to_step(self):
        resume = self.create_resume(save_mode="draft", current_step="4")
        self.assertIsNotNone(resume)
        self.assertEqual(resume.title, "Software Developer Resume")

    def test_resume_titles_are_unique_per_student(self):
        first = self.create_resume(title="Target Resume")
        second = self.create_resume(title="Target Resume 2")
        self.assertNotEqual(first.pk, second.pk)
        self.assertEqual(Resume.objects.filter(student=self.student).count(), 2)

    def test_edit_resume_increments_version_and_updates_data(self):
        resume = self.create_resume()
        old_version = resume.version
        self.client.force_login(self.user)
        payload = self.resume_payload(title="Updated Resume", personal_name="Arun K Kumar")
        response = self.client.post(reverse("resumes:resume_edit", args=[resume.pk]), payload)
        self.assertEqual(response.status_code, 302)
        resume.refresh_from_db()
        self.assertEqual(resume.title, "Updated Resume")
        self.assertEqual(resume.version, old_version + 1)
        self.assertEqual(resume.personal_data["name"], "Arun K Kumar")

    def test_edit_draft_stays_on_builder_step(self):
        resume = self.create_resume()
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("resumes:resume_edit", args=[resume.pk]),
            self.resume_payload(save_mode="draft", current_step="5"),
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("step=5", response["Location"])

    def test_invalid_phone_is_rejected(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("resumes:resume_create"),
            self.resume_payload(personal_phone="not-a-phone"),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Resume.objects.filter(student=self.student).count(), 0)
        self.assertContains(response, "valid phone number")

    def test_javascript_url_is_discarded(self):
        resume = self.create_resume(personal_github="javascript:alert(1)")
        self.assertEqual(resume.personal_data["github"], "")


class ResumeManagementTests(ResumeTestBase):
    def test_my_resumes_lists_only_own_resumes(self):
        own = self.create_resume()
        other = Resume.objects.create(student=self.other_student, title="Other Resume", template=self.modern)
        self.client.force_login(self.user)
        response = self.client.get(reverse("resumes:resume_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, own.title)
        self.assertNotContains(response, other.title)
        self.assertContains(response, "Create Resume")

    def test_staff_sees_admin_list(self):
        own = self.create_resume()
        other = Resume.objects.create(student=self.other_student, title="Other Resume", template=self.modern)
        self.client.force_login(self.staff)
        response = self.client.get(reverse("resumes:resume_list"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, own.title)
        self.assertContains(response, other.title)
        self.assertTemplateUsed(response, "resumes/resume_list_admin.html")

    def test_duplicate_resume_copies_content(self):
        resume = self.create_resume()
        self.client.force_login(self.user)
        response = self.client.post(reverse("resumes:resume_duplicate", args=[resume.pk]))
        self.assertEqual(response.status_code, 302)
        duplicate = Resume.objects.filter(student=self.student).exclude(pk=resume.pk).get()
        self.assertEqual(duplicate.title, f"{resume.title} (Copy)")
        self.assertEqual(duplicate.personal_data, resume.personal_data)
        self.assertEqual(duplicate.education_data, resume.education_data)
        self.assertFalse(duplicate.is_primary)

    def test_rename_resume(self):
        resume = self.create_resume()
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("resumes:resume_rename", args=[resume.pk]), {"title": "Renamed Resume"}
        )
        self.assertEqual(response.status_code, 302)
        resume.refresh_from_db()
        self.assertEqual(resume.title, "Renamed Resume")

    def test_rename_rejects_duplicate_title(self):
        first = self.create_resume(title="First Resume")
        second = self.create_resume(title="Second Resume")
        self.client.force_login(self.user)
        self.client.post(reverse("resumes:resume_rename", args=[second.pk]), {"title": first.title})
        second.refresh_from_db()
        self.assertEqual(second.title, "Second Resume")

    def test_delete_resume_promotes_replacement(self):
        resume = self.create_resume(title="Primary Resume")
        other = Resume.objects.create(student=self.student, title="Backup Resume", template=self.modern)
        self.client.force_login(self.user)
        response = self.client.post(reverse("resumes:resume_delete", args=[resume.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Resume.objects.filter(pk=resume.pk).exists())
        other.refresh_from_db()
        self.assertTrue(other.is_primary)

    def test_set_primary_resume(self):
        first = self.create_resume(title="First Resume")
        second = self.create_resume(title="Second Resume")
        self.client.force_login(self.user)
        response = self.client.post(reverse("resumes:resume_set_primary", args=[second.pk]))
        self.assertEqual(response.status_code, 302)
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertFalse(first.is_primary)
        self.assertTrue(second.is_primary)

    def test_ats_score_calculation(self):
        resume = self.create_resume()
        self.client.force_login(self.user)
        response = self.client.get(reverse("resumes:calculate_ats_score", args=[resume.pk]))
        self.assertEqual(response.status_code, 302)
        resume.refresh_from_db()
        self.assertIsNotNone(resume.ats_score)
        self.assertGreater(resume.ats_score, 0)
        self.assertLessEqual(resume.ats_score, 100)


class ResumePreviewAndPdfTests(ResumeTestBase):
    def test_preview_page_embeds_document_iframe(self):
        resume = self.create_resume()
        self.client.force_login(self.user)
        response = self.client.get(reverse("resumes:resume_preview", args=[resume.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("resumes:resume_document", args=[resume.pk]))
        self.assertContains(response, "Download PDF")

    def test_preview_template_change(self):
        resume = self.create_resume()
        classic = ResumeTemplate.objects.get(slug="classic")
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("resumes:resume_preview", args=[resume.pk]), {"template_id": str(classic.pk)}
        )
        self.assertEqual(response.status_code, 302)
        resume.refresh_from_db()
        self.assertEqual(resume.template, classic)

    def test_pdf_download_returns_pdf_bytes(self):
        resume = self.create_resume()
        self.client.force_login(self.user)
        fake_pdf = b"%PDF-1.4 fake pdf content for tests"
        with mock.patch("resumes.views.html_to_pdf", return_value=fake_pdf) as mocked:
            response = self.client.get(reverse("resumes:resume_download_pdf", args=[resume.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn("attachment;", response["Content-Disposition"])
        self.assertEqual(response.content, fake_pdf)
        mocked.assert_called_once()
        # The rendered HTML is the same single-source document.
        rendered_html = mocked.call_args[0][0]
        self.assertIn("tpl-modern", rendered_html)
        self.assertIn("Arun Kumar", rendered_html)

    def test_pdf_failure_redirects_with_message(self):
        resume = self.create_resume()
        self.client.force_login(self.user)
        with mock.patch("resumes.views.html_to_pdf", return_value=None):
            response = self.client.get(reverse("resumes:resume_download_pdf", args=[resume.pk]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], reverse("resumes:resume_preview", args=[resume.pk]))


class ResumePermissionTests(ResumeTestBase):
    def setUp(self):
        self.resume = self.create_resume()

    def assert_forbidden(self, response):
        self.assertEqual(response.status_code, 403)

    def test_other_student_cannot_view_preview(self):
        self.client.force_login(self.other_user)
        self.assert_forbidden(self.client.get(reverse("resumes:resume_preview", args=[self.resume.pk])))

    def test_other_student_cannot_view_document(self):
        self.client.force_login(self.other_user)
        self.assert_forbidden(self.client.get(reverse("resumes:resume_document", args=[self.resume.pk])))

    def test_other_student_cannot_download_pdf(self):
        self.client.force_login(self.other_user)
        self.assert_forbidden(self.client.get(reverse("resumes:resume_download_pdf", args=[self.resume.pk])))

    def test_other_student_cannot_edit(self):
        self.client.force_login(self.other_user)
        self.assert_forbidden(self.client.get(reverse("resumes:resume_edit", args=[self.resume.pk])))

    def test_other_student_cannot_duplicate_rename_or_delete(self):
        self.client.force_login(self.other_user)
        for name in ("resume_duplicate", "resume_rename", "resume_delete", "resume_set_primary"):
            response = self.client.post(reverse(f"resumes:{name}", args=[self.resume.pk]), {"title": "Hacked"})
            self.assert_forbidden(response)
        self.assertTrue(Resume.objects.filter(pk=self.resume.pk).exists())

    def test_staff_can_view_any_document(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("resumes:resume_document", args=[self.resume.pk]))
        self.assertEqual(response.status_code, 200)

    def test_anonymous_is_redirected_to_login(self):
        self.client.logout()
        response = self.client.get(reverse("resumes:resume_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/accounts/login/", response["Location"])

    def test_live_preview_requires_student_profile(self):
        no_profile = User.objects.create_user(
            email="noprofile@example.com", password="TestPass123!", role="STUDENT"
        )
        self.client.force_login(no_profile)
        response = self.client.post(reverse("resumes:resume_live_preview"), {"personal_name": "X"})
        self.assert_forbidden(response)

    def test_approval_requires_placement_officer(self):
        self.client.force_login(self.user)
        self.assert_forbidden(self.client.post(reverse("resumes:resume_approve", args=[self.resume.pk])))

    def test_staff_can_approve_resume(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse("resumes:resume_approve", args=[self.resume.pk]))
        self.assertEqual(response.status_code, 302)
        self.resume.refresh_from_db()
        self.assertTrue(self.resume.is_approved)
        self.assertEqual(self.resume.approved_by, self.staff)
