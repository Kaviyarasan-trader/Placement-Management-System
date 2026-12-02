# Generated manually for resume template system improvements

from django.db import migrations, models


def seed_resume_templates(apps, schema_editor):
    ResumeTemplate = apps.get_model("resumes", "ResumeTemplate")
    templates = [
        ("modern", "Modern Professional", "Clean modern layout with strong section headings, ideal for most students and freshers."),
        ("classic", "Classic Minimal", "Simple single-column ATS-friendly layout with clear typography and spacing."),
        ("two_column", "Professional Two-Column", "Balanced two-column design with skills and details in a side panel."),
        ("elegant", "Elegant Corporate", "Refined corporate style with polished headings and professional presentation."),
        ("fresh", "Fresh Graduate", "Student-focused layout emphasizing education, projects, skills, and potential."),
    ]
    for slug, name, desc in templates:
        obj, created = ResumeTemplate.objects.get_or_create(
            slug=slug,
            defaults={"name": name, "description": desc, "is_active": True, "template_file": ""},
        )
        if not created:
            changed = False
            if not obj.name:
                obj.name = name; changed = True
            if not obj.description:
                obj.description = desc; changed = True
            if not obj.is_active:
                obj.is_active = True; changed = True
            if changed:
                obj.save()


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("resumes", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="resumetemplate",
            name="slug",
            field=models.SlugField(blank=True, default="", max_length=80),
        ),
        migrations.AlterField(
            model_name="resumetemplate",
            name="template_file",
            field=models.FileField(blank=True, default="", upload_to="resume_templates/"),
        ),
        migrations.AddField(
            model_name="resume",
            name="personal_data",
            field=models.JSONField(blank=True, default=dict),
        ),
        migrations.RunPython(seed_resume_templates, noop),
    ]
