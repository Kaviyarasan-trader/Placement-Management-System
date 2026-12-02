from django import template

register = template.Library()


@register.filter(name='has_role')
def has_role(user, role_string):
    roles = [r.strip() for r in role_string.split(',')]
    return user.role in roles or user.role == 'SUPER_ADMIN'


@register.filter(name='get_role_display')
def get_role_display(role):
    display_map = {
        'SUPER_ADMIN': 'Super Admin',
        'PRINCIPAL': 'Principal',
        'PLACEMENT_OFFICER': 'Placement Officer',
        'HOD': 'Head of Department',
        'CLASS_ADVISOR': 'Class Advisor',
        'STUDENT': 'Student',
    }
    return display_map.get(role, role)


@register.filter(name='add_class')
def add_class(field, css_class):
    return field.as_widget(attrs={"class": css_class})


@register.simple_tag(takes_context=True)
def site_url(context):
    """Absolute public site URL for og:/canonical links.

    Prefers the SITE_URL setting; falls back to the current request's
    absolute URI (HTTPS-aware via SECURE_PROXY_SSL_HEADER on PythonAnywhere).
    """
    from django.conf import settings
    configured = getattr(settings, "SITE_URL", "")
    if configured:
        return configured
    request = context.get("request")
    if request is not None:
        try:
            return request.build_absolute_uri("/").rstrip("/")
        except Exception:
            pass
    return ""


@register.filter(name='get_initials')
def get_initials(full_name):
    parts = full_name.split()
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    return full_name[:2].upper() if full_name else 'NA'


@register.filter(name='multiply')
def multiply(value, arg):
    try:
        return float(value) * float(arg)
    except (TypeError, ValueError):
        return 0
