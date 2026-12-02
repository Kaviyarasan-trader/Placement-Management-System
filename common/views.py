from django.contrib.auth.decorators import login_required
from django.db import connection
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_safe


@require_safe
def health_check(request):
    """Lightweight readiness probe for uptime monitoring."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "error", "database": "unavailable"}, status=503)

    return JsonResponse({"status": "ok", "database": "ok"})


@login_required
def global_search(request):
    """Global navbar search across students, companies, drives, staff and users."""
    q = request.GET.get('q', '').strip()
    results = {}
    total = 0

    if q:
        is_student = request.user.role == 'STUDENT'

        from companies.models import Company
        companies = Company.objects.filter(
            Q(name__icontains=q) | Q(industry__icontains=q) | Q(city__icontains=q)
        )[:10]
        results['companies'] = companies

        from placements.models import PlacementDrive
        drives = PlacementDrive.objects.filter(
            Q(title__icontains=q) | Q(company__name__icontains=q)
        ).select_related('company')[:10]
        results['drives'] = drives

        if not is_student:
            from students.models import Student
            students = Student.objects.filter(
                Q(register_number__icontains=q)
                | Q(roll_number__icontains=q)
                | Q(phone__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
                | Q(user__email__icontains=q)
            ).select_related('user', 'department')[:10]
            results['students'] = students

            from staff.models import StaffProfile
            staff = StaffProfile.objects.filter(
                Q(employee_id__icontains=q)
                | Q(designation__icontains=q)
                | Q(user__first_name__icontains=q)
                | Q(user__last_name__icontains=q)
                | Q(user__email__icontains=q)
            ).select_related('user', 'department')[:10]
            results['staff'] = staff

            from accounts.models import User
            users = User.objects.filter(
                Q(email__icontains=q)
                | Q(first_name__icontains=q)
                | Q(last_name__icontains=q)
            ).exclude(pk=request.user.pk)[:10]
            results['users'] = users

        total = sum(len(v) for v in results.values())

    return render(request, 'common/search_results.html', {
        'q': q,
        'results': results,
        'total': total,
    })
