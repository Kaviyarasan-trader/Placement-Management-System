from django.contrib.auth import get_user_model
from django.db.models import Q

from academics.models import Section

User = get_user_model()

ROLE_SUPER = 'SUPER_ADMIN'
ROLE_PRINCIPAL = 'PRINCIPAL'
ROLE_PO = 'PLACEMENT_OFFICER'
ROLE_HOD = 'HOD'
ROLE_CA = 'CLASS_ADVISOR'
ROLE_STUDENT = 'STUDENT'

STAFF_ROLES = [ROLE_SUPER, ROLE_PRINCIPAL, ROLE_PO]


def is_super_or_principal(user):
    return bool(
        user
        and user.is_authenticated
        and (user.is_superuser or user.role in [ROLE_SUPER, ROLE_PRINCIPAL])
    )


def can_send_notifications(user):
    return bool(user and user.is_authenticated and user.role != ROLE_STUDENT)


def get_advised_sections(user):
    if not user or not user.is_authenticated:
        return Section.objects.none()
    return Section.objects.filter(class_advisor=user, is_active=True)


def get_hod_departments(user):
    from academics.models import Department

    if not user or not user.is_authenticated:
        return Department.objects.none()
    return Department.objects.filter(
        Q(hod=user) | Q(staff__user=user, staff__is_active=True)
    ).distinct()


def _base_users():
    return (
        User.objects.filter(is_active=True)
        .select_related('staff_profile')
        .order_by('first_name', 'last_name', 'email')
    )


def get_allowed_recipient_groups(user):
    """Return list of group dicts allowed for sender."""
    if not can_send_notifications(user):
        return []

    if is_super_or_principal(user):
        return [
            {
                'key': 'all_users',
                'label': 'All Users',
                'description': 'Every active user in the system',
            }
        ]

    if user.role == ROLE_PO:
        return [
            {'key': 'hods', 'label': 'HODs', 'description': 'All active HODs'},
            {
                'key': 'class_advisors',
                'label': 'Class Advisors',
                'description': 'All active Class Advisors',
            },
            {
                'key': 'staff',
                'label': 'Staff',
                'description': 'All active administrative staff',
            },
        ]

    if user.role == ROLE_HOD:
        return [
            {
                'key': 'class_advisors',
                'label': 'Class Advisors',
                'description': 'Class Advisors in your department',
            },
            {
                'key': 'students',
                'label': 'Students',
                'description': 'Students in your department',
            },
        ]

    if user.role == ROLE_CA:
        sections = get_advised_sections(user)
        sec_label = ', '.join(str(s) for s in sections[:3])
        if sections.count() > 3:
            sec_label += f' (+{sections.count() - 3} more)'
        desc = (
            f'Students in your assigned section(s): {sec_label}'
            if sections.exists()
            else 'No assigned sections'
        )
        return [{'key': 'my_students', 'label': 'My Students', 'description': desc}]

    return []


def get_allowed_users_queryset(user):
    """All users the sender is allowed to target (individual or group)."""
    if not can_send_notifications(user):
        return User.objects.none()

    qs = _base_users()
    if is_super_or_principal(user):
        return qs.exclude(pk=user.pk)

    if user.role == ROLE_PO:
        return qs.filter(role__in=[ROLE_HOD, ROLE_CA] + STAFF_ROLES).exclude(pk=user.pk)

    if user.role == ROLE_HOD:
        dept_ids = list(get_hod_departments(user).values_list('id', flat=True))
        ca_q = Q(role=ROLE_CA, staff_profile__department_id__in=dept_ids)
        student_q = Q(
            role=ROLE_STUDENT,
            student_profile__department_id__in=dept_ids,
            student_profile__is_deleted=False,
        )
        ca_section_q = Q(
            role=ROLE_CA, advised_sections__year__course__department_id__in=dept_ids
        )
        return qs.filter(ca_q | ca_section_q | student_q).exclude(pk=user.pk).distinct()

    if user.role == ROLE_CA:
        section_ids = list(get_advised_sections(user).values_list('id', flat=True))
        return (
            qs.filter(
                role=ROLE_STUDENT,
                student_profile__section_id__in=section_ids,
                student_profile__is_deleted=False,
            )
            .exclude(pk=user.pk)
            .distinct()
        )

    return User.objects.none()


def get_group_users_queryset(user, group_key):
    """Users in a specific allowed group."""
    allowed = {g['key'] for g in get_allowed_recipient_groups(user)}
    if group_key not in allowed:
        return User.objects.none()

    qs = _base_users().exclude(pk=user.pk)
    if group_key == 'all_users':
        return qs

    if group_key == 'hods':
        return qs.filter(role=ROLE_HOD)

    if group_key == 'class_advisors':
        if user.role == ROLE_HOD:
            dept_ids = list(get_hod_departments(user).values_list('id', flat=True))
            return qs.filter(role=ROLE_CA).filter(
                Q(staff_profile__department_id__in=dept_ids)
                | Q(advised_sections__year__course__department_id__in=dept_ids)
            ).distinct()
        return qs.filter(role=ROLE_CA)

    if group_key == 'staff':
        return qs.filter(role__in=STAFF_ROLES)

    if group_key == 'students':
        if user.role == ROLE_HOD:
            dept_ids = list(get_hod_departments(user).values_list('id', flat=True))
            return qs.filter(
                role=ROLE_STUDENT,
                student_profile__department_id__in=dept_ids,
                student_profile__is_deleted=False,
            ).distinct()
        return qs.filter(role=ROLE_STUDENT)

    if group_key == 'my_students':
        section_ids = list(get_advised_sections(user).values_list('id', flat=True))
        return qs.filter(
            role=ROLE_STUDENT,
            student_profile__section_id__in=section_ids,
            student_profile__is_deleted=False,
        ).distinct()

    return User.objects.none()


def resolve_recipient_ids(user, selected_user_ids=None, selected_groups=None):
    """Validate and resolve final recipient user IDs. Returns (ids, errors)."""
    selected_user_ids = [int(x) for x in (selected_user_ids or []) if str(x).strip()]
    selected_groups = [g for g in (selected_groups or []) if g]

    if not can_send_notifications(user):
        return [], ['You do not have permission to send notifications.']

    if not selected_user_ids and not selected_groups:
        return [], ['Please select at least one recipient or recipient group.']

    allowed_groups = {g['key'] for g in get_allowed_recipient_groups(user)}
    invalid_groups = [g for g in selected_groups if g not in allowed_groups]
    if invalid_groups:
        return [], ['You selected an invalid recipient group.']

    allowed_ids = set(get_allowed_users_queryset(user).values_list('id', flat=True))
    resolved = set()

    for gid in selected_groups:
        resolved.update(get_group_users_queryset(user, gid).values_list('id', flat=True))

    if selected_user_ids:
        invalid_users = [uid for uid in selected_user_ids if uid not in allowed_ids]
        if invalid_users:
            return [], ['One or more selected recipients are not allowed for your role.']
        resolved.update(selected_user_ids)

    resolved.discard(user.pk)
    if not resolved:
        return [], ['No valid recipients found for your selection.']
    return sorted(resolved), []
