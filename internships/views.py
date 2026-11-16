from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Internship, InternshipApplication, InternshipEnrollment
from .forms import InternshipForm, InternshipApplicationForm
from accounts.decorators import role_required


@login_required
def internship_list(request):
    internships = Internship.objects.select_related('company', 'department').all()
    status = request.GET.get('status', '')
    if status:
        internships = internships.filter(status=status)
    return render(request, 'internships/internship_list.html', {
        'internships': internships, 'status_choices': Internship.STATUS_CHOICES,
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def internship_create(request):
    if request.method == 'POST':
        form = InternshipForm(request.POST)
        if form.is_valid():
            internship = form.save(commit=False)
            internship.created_by = request.user
            internship.save()
            messages.success(request, 'Internship created.')
            return redirect('internships:internship_detail', pk=internship.pk)
    else:
        form = InternshipForm()
    return render(request, 'internships/internship_create.html', {'form': form})


@login_required
def internship_detail(request, pk):
    internship = get_object_or_404(Internship.objects.select_related('company'), pk=pk)
    applications = internship.applications.select_related('student', 'student__user').all()
    enrollments = InternshipEnrollment.objects.filter(
        application__internship=internship
    ).select_related('student', 'student__user')
    return render(request, 'internships/internship_detail.html', {
        'internship': internship, 'applications': applications, 'enrollments': enrollments,
    })


@login_required
def internship_apply(request, pk):
    internship = get_object_or_404(Internship, pk=pk)
    student = getattr(request.user, 'student_profile', None)
    if not student:
        messages.error(request, 'Only students can apply.')
        return redirect('internships:internship_list')
    if InternshipApplication.objects.filter(internship=internship, student=student).exists():
        messages.warning(request, 'Already applied.')
        return redirect('internships:internship_detail', pk=pk)
    if request.method == 'POST':
        form = InternshipApplicationForm(request.POST, request.FILES)
        if form.is_valid():
            app = form.save(commit=False)
            app.student = student
            app.internship = internship
            app.save()
            messages.success(request, 'Application submitted.')
            return redirect('internships:internship_detail', pk=pk)
    else:
        form = InternshipApplicationForm()
    return render(request, 'internships/internship_apply.html', {'form': form, 'internship': internship})
