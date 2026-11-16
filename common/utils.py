from django.core.paginator import Paginator, EmptyPage


def get_current_academic_year():
    from academics.models import AcademicYear
    return AcademicYear.objects.filter(is_current=True).first()


def get_client_ip(request):
    x_forwarded = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded:
        return x_forwarded.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR', '127.0.0.1')


def paginate_queryset(request, queryset, per_page=20):
    paginator = Paginator(queryset, per_page)
    page = request.GET.get('page')
    try:
        items = paginator.page(page)
    except EmptyPage:
        items = paginator.page(paginator.num_pages)
    return items


def calculate_cgpa(marks_queryset):
    total = 0
    count = 0
    for m in marks_queryset:
        if m.sgpa:
            total += float(m.sgpa)
            count += 1
    return round(total / count, 2) if count else 0
