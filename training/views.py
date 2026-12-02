from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
import secrets
from .models import TrainingCategory, TrainingProgram, TrainingSession, TrainingAttendance
from .forms import TrainingCategoryForm, TrainingProgramForm, TrainingSessionForm
from accounts.decorators import role_required


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def training_category_list(request):
    categories = TrainingCategory.objects.all()
    return render(request, 'training/training_category_list.html', {'categories': categories})


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def training_category_create(request):
    if request.method == 'POST':
        form = TrainingCategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Training category created.')
            return redirect('training:category_list')
    else:
        form = TrainingCategoryForm()
    return render(request, 'training/training_category_form.html', {
        'form': form, 'title': 'Add Training Category', 'action': 'Create',
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def training_category_update(request, pk):
    category = get_object_or_404(TrainingCategory, pk=pk)
    if request.method == 'POST':
        form = TrainingCategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, 'Training category updated.')
            return redirect('training:category_list')
    else:
        form = TrainingCategoryForm(instance=category)
    return render(request, 'training/training_category_form.html', {
        'form': form, 'category': category,
        'title': 'Edit Training Category', 'action': 'Update',
    })


@login_required
@role_required('SUPER_ADMIN', 'PLACEMENT_OFFICER')
def training_category_delete(request, pk):
    category = get_object_or_404(TrainingCategory, pk=pk)
    session_key = f'training_category_delete_{pk}'
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        if code != request.session.get(session_key, ''):
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('training:category_delete', pk=pk)
        request.session.pop(session_key, None)
        if category.programs.exists():
            messages.error(
                request,
                'This category is still used by training programs and cannot be deleted.',
            )
            return redirect('training:category_list')
        category.delete()
        messages.success(request, 'Training category deleted.')
        return redirect('training:category_list')
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'training/training_category_confirm_delete.html', {
        'category': category, 'confirm_code': code,
    })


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
    return render(request, 'training/training_program_create.html', {
        'form': form, 'title': 'Create Training Program', 'action': 'Create',
    })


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
    return render(request, 'training/training_program_create.html', {
        'form': form, 'program': program,
        'title': 'Edit Training Program', 'action': 'Update',
    })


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
    enrollments = list(
        session.program.enrollments.filter(status='ENROLLED').select_related('student', 'student__user')
    )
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

    attendance_map = {
        attendance.student_id: attendance.is_present
        for attendance in session.attendances.all()
    }
    for enrollment in enrollments:
        enrollment.is_present = attendance_map.get(enrollment.student_id, True)

    return render(request, 'training/training_attendance_form.html', {
        'session': session, 'enrollments': enrollments,
    })
