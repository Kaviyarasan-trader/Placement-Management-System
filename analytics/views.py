from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from students.models import Student
from placements.models import PlacementDrive, PlacementResult, PlacementApplication
from companies.models import Company
from alumni.models import AlumniProfile
from accounts.decorators import role_required


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def placement_analytics(request):
    total_students = Student.objects.filter(is_active=True, is_deleted=False).count()
    total_placed = PlacementResult.objects.filter(result='SELECTED').values('student').distinct().count()
    placement_rate = round((total_placed / total_students * 100), 1) if total_students else 0
    total_companies = Company.objects.filter(is_active=True).count()
    total_drives = PlacementDrive.objects.count()
    avg_package = PlacementResult.objects.filter(
        result='SELECTED', package_offered__isnull=False
    ).values_list('package_offered', flat=True)
    avg_package = round(sum(avg_package) / len(avg_package), 2) if avg_package else 0
    dept_wise = {}
    for s in Student.objects.filter(is_active=True, is_deleted=False).select_related('department'):
        dept_name = s.department.name if s.department else 'Unknown'
        dept_wise[dept_name] = dept_wise.get(dept_name, 0) + 1
    placed_dept = {}
    for r in PlacementResult.objects.filter(result='SELECTED').select_related('student__department'):
        dept_name = r.student.department.name if r.student.department else 'Unknown'
        placed_dept[dept_name] = placed_dept.get(dept_name, 0) + 1
    status_dist = {}
    for r in PlacementResult.objects.values('result').annotate(count=__import__('django.db.models', fromlist=['Count']).Count('id')):
        status_dist[r['result']] = r['count']
    package_ranges = {'0-3 LPA': 0, '3-5 LPA': 0, '5-8 LPA': 0, '8-12 LPA': 0, '12+ LPA': 0}
    for p in PlacementResult.objects.filter(result='SELECTED', package_offered__isnull=False).values_list('package_offered', flat=True):
        p = float(p)
        if p < 3: package_ranges['0-3 LPA'] += 1
        elif p < 5: package_ranges['3-5 LPA'] += 1
        elif p < 8: package_ranges['5-8 LPA'] += 1
        elif p < 12: package_ranges['8-12 LPA'] += 1
        else: package_ranges['12+ LPA'] += 1
    context = {
        'total_students': total_students,
        'total_placed': total_placed,
        'placement_rate': placement_rate,
        'total_companies': total_companies,
        'total_drives': total_drives,
        'avg_package': avg_package,
        'dept_wise': dept_wise,
        'placed_dept': placed_dept,
        'status_dist': status_dist,
        'package_ranges': package_ranges,
    }
    return render(request, 'analytics/placement_analytics.html', context)


@login_required
@role_required('SUPER_ADMIN', 'PRINCIPAL', 'PLACEMENT_OFFICER')
def student_analytics(request):
    total = Student.objects.filter(is_active=True, is_deleted=False).count()
    gender_dist = {}
    for s in Student.objects.filter(is_active=True, is_deleted=False):
        g = s.get_gender_display() if s.gender else 'Unknown'
        gender_dist[g] = gender_dist.get(g, 0) + 1
    dept_dist = {}
    for s in Student.objects.filter(is_active=True, is_deleted=False).select_related('department'):
        d = s.department.name if s.department else 'Unknown'
        dept_dist[d] = dept_dist.get(d, 0) + 1
    year_dist = {}
    for s in Student.objects.filter(is_active=True, is_deleted=False).select_related('year'):
        y = str(s.year) if s.year else 'Unknown'
        year_dist[y] = year_dist.get(y, 0) + 1
    community_dist = {}
    for s in Student.objects.filter(is_active=True, is_deleted=False):
        c = s.community or 'Unknown'
        community_dist[c] = community_dist.get(c, 0) + 1
    context = {
        'total': total,
        'gender_dist': gender_dist,
        'dept_dist': dept_dist,
        'year_dist': year_dist,
        'community_dist': community_dist,
    }
    return render(request, 'analytics/student_analytics.html', context)
