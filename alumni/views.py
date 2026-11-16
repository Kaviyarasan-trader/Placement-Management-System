from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.paginator import Paginator
from .models import AlumniProfile, AlumniEvent, AlumniFeedback
from .forms import AlumniProfileForm, AlumniEventForm, AlumniFeedbackForm
from accounts.decorators import role_required


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER', 'PRINCIPAL')
def alumni_list(request):
    alumni = AlumniProfile.objects.select_related('user', 'department').all()
    query = request.GET.get('q', '')
    dept = request.GET.get('department', '')
    if query:
        alumni = alumni.filter(user__first_name__icontains=query)
    if dept:
        alumni = alumni.filter(department_id=dept)
    paginator = Paginator(alumni, 20)
    page = request.GET.get('page')
    alumni = paginator.get_page(page)
    return render(request, 'alumni/alumni_list.html', {'alumni': alumni, 'query': query})


@login_required
def alumni_detail(request, pk):
    alumni = get_object_or_404(AlumniProfile.objects.select_related('user', 'department'), pk=pk)
    return render(request, 'alumni/alumni_detail.html', {'alumni': alumni})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def alumni_register(request):
    if request.method == 'POST':
        form = AlumniProfileForm(request.POST)
        if form.is_valid():
            alumni = form.save()
            messages.success(request, 'Alumni registered.')
            return redirect('alumni:alumni_detail', pk=alumni.pk)
    else:
        form = AlumniProfileForm()
    return render(request, 'alumni/alumni_event_form.html', {'form': form, 'title': 'Register Alumni'})


@login_required
def alumni_event_list(request):
    events = AlumniEvent.objects.all()
    return render(request, 'alumni/alumni_event_list.html', {'events': events})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def alumni_event_create(request):
    if request.method == 'POST':
        form = AlumniEventForm(request.POST)
        if form.is_valid():
            event = form.save(commit=False)
            event.created_by = request.user
            event.save()
            messages.success(request, 'Event created.')
            return redirect('alumni:alumni_event_list')
    else:
        form = AlumniEventForm()
    return render(request, 'alumni/alumni_event_form.html', {'form': form, 'title': 'Create Event'})


@login_required
def alumni_feedback_add(request):
    if request.method == 'POST':
        form = AlumniFeedbackForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Feedback submitted.')
            return redirect('alumni:alumni_list')
    else:
        form = AlumniFeedbackForm()
    return render(request, 'alumni/alumni_feedback_form.html', {'form': form})
