from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import TrainingCategory, TrainingProgram, TrainingSession, TrainingEnrollment, TrainingAttendance
from .forms import TrainingProgramForm, TrainingSessionForm, TrainingAttendanceForm
from accounts.decorators import role_required


@login_required
def training_program_list(request):
    programs = TrainingProgram.objects.select_related('category', 'academic_year').all()
    cat = request.GET.get('category', '')
    if cat:
        programs = programs.filter(category_id=cat)
    categories = TrainingCategory.objects.filter(is_active=True)
    return render(request, 'training/training_program_list.html', {
        'programs': programs, 'categories': categories, 'selected_cat': cat,
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def training_program_create(request):
    if request.method == 'POST':
        form = TrainingProgramForm(request.POST)
        if form.is_valid():
            program = form.save(commit=False)
            program.created_by = request.user
            program.save()
            messages.success(request, 'Training program created.')
            return redirect('training:program_list')
    else:
        form = TrainingProgramForm()
    return render(request, 'training/training_program_create.html', {'form': form})


@login_required
def training_program_detail(request, pk):
    program = get_object_or_404(TrainingProgram, pk=pk)
    sessions = program.sessions.all()
    enrollments = program.enrollments.select_related('student', 'student__user').all()
    return render(request, 'training/training_program_detail.html', {
        'program': program, 'sessions': sessions, 'enrollments': enrollments,
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def training_program_update(request, pk):
    program = get_object_or_404(TrainingProgram, pk=pk)
    if request.method == 'POST':
        form = TrainingProgramForm(request.POST, instance=program)
        if form.is_valid():
            form.save()
            messages.success(request, 'Program updated.')
            return redirect('training:program_detail', pk=pk)
    else:
        form = TrainingProgramForm(instance=program)
    return render(request, 'training/training_program_create.html', {'form': form, 'program': program})


@login_required
def training_session_list(request, program_pk):
    program = get_object_or_404(TrainingProgram, pk=program_pk)
    sessions = program.sessions.all()
    return render(request, 'training/training_session_list.html', {'program': program, 'sessions': sessions})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def training_session_create(request, program_pk):
    program = get_object_or_404(TrainingProgram, pk=program_pk)
    if request.method == 'POST':
        form = TrainingSessionForm(request.POST, request.FILES)
        if form.is_valid():
            session = form.save(commit=False)
            session.program = program
            session.save()
            messages.success(request, 'Session created.')
            return redirect('training:session_list', program_pk=program_pk)
    else:
        form = TrainingSessionForm()
    return render(request, 'training/training_session_form.html', {'form': form, 'program': program})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def training_attendance_mark(request, session_pk):
    session = get_object_or_404(TrainingSession, pk=session_pk)
    enrollments = session.program.enrollments.filter(status='ENROLLED').select_related('student', 'student__user')
    if request.method == 'POST':
        for enrollment in enrollments:
            present = request.POST.get(f'present_{enrollment.student_id}') == 'on'
            TrainingAttendance.objects.update_or_create(
                session=session, student=enrollment.student,
                defaults={'is_present': present}
            )
        session.is_completed = True
        session.save()
        messages.success(request, 'Attendance marked.')
        return redirect('training:session_list', program_pk=session.program_id)
    return render(request, 'training/training_attendance_form.html', {
        'session': session, 'enrollments': enrollments,
    })
