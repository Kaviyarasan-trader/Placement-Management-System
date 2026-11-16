import secrets
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from placements.models import PlacementDrive

from .forms import (
    BulkResultEntryForm,
    BulkInterviewScheduleForm,
    IndividualResultForm,
    InterviewResultForm,
    InterviewRoundForm,
    InterviewScheduleForm,
    MockInterviewForm,
)
from .models import (
    InterviewResult,
    InterviewRound,
    InterviewSchedule,
    MockInterview,
)


def _is_staff(user):
    return user.role in ('SUPER_ADMIN', 'PLACEMENT_OFFICER', 'PRINCIPAL') or user.is_superuser


def _is_placement_officer(user):
    return user.role in ('SUPER_ADMIN', 'PLACEMENT_OFFICER') or user.is_superuser


def _get_student(user):
    if hasattr(user, "student_profile"):
        return user.student_profile
    return None


# ---------------------------------------------------------------------------
# Interview Rounds
# ---------------------------------------------------------------------------

@login_required
def round_list(request):
    user = request.user
    drive_id = request.GET.get("drive")

    if _is_staff(user):
        rounds = InterviewRound.objects.select_related("drive", "drive__company").all()
    else:
        rounds = InterviewRound.objects.select_related("drive", "drive__company").all()

    if drive_id:
        rounds = rounds.filter(drive_id=drive_id)

    drives = PlacementDrive.objects.all() if _is_staff(user) else PlacementDrive.objects.all()
    selected_drive = drive_id

    return render(
        request,
        "interviews/round_list.html",
        {"rounds": rounds, "drives": drives, "selected_drive": selected_drive},
    )


@login_required
def round_create(request):
    if not _is_placement_officer(request.user):
        return HttpResponseForbidden("Only placement officers can create interview rounds.")

    if request.method == "POST":
        form = InterviewRoundForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Interview round created successfully.")
            return redirect("interviews:round_list")
    else:
        form = InterviewRoundForm()
    return render(request, "interviews/round_form.html", {"form": form, "action": "Create"})


@login_required
def round_update(request, pk):
    if not _is_placement_officer(request.user):
        return HttpResponseForbidden("Only placement officers can update interview rounds.")

    round_obj = get_object_or_404(InterviewRound, pk=pk)

    if request.method == "POST":
        form = InterviewRoundForm(request.POST, instance=round_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Interview round updated successfully.")
            return redirect("interviews:round_list")
    else:
        form = InterviewRoundForm(instance=round_obj)
    return render(request, "interviews/round_form.html", {"form": form, "action": "Update"})


@login_required
def round_delete(request, pk):
    if not _is_placement_officer(request.user):
        return HttpResponseForbidden("Only placement officers can delete interview rounds.")

    round_obj = get_object_or_404(InterviewRound, pk=pk)
    session_key = f"round_delete_{pk}"
    if request.method == 'POST':
        code = request.POST.get('confirm_code', '').strip()
        stored = request.session.get(session_key, '')
        if code != stored:
            messages.error(request, 'Invalid confirmation code. Please try again.')
            return redirect('interviews:round_delete', pk=pk)
        request.session.pop(session_key, None)
        round_obj.delete()
        messages.success(request, "Interview round deleted.")
        return redirect("interviews:round_list")
    code = ''.join(secrets.choice('ABCDEFGHJKLMNPQRSTUVWXYZ23456789') for _ in range(6))
    request.session[session_key] = code
    return render(request, 'interviews/round_delete.html', {
        'round': round_obj,
        'confirm_code': code,
    })


# ---------------------------------------------------------------------------
# Interview Schedules
# ---------------------------------------------------------------------------

@login_required
def interview_schedule_list(request):
    user = request.user
    schedules = InterviewSchedule.objects.select_related(
        "drive", "student", "student__user", "round"
    ).all()

    status_filter = request.GET.get("status", "")
    drive_filter = request.GET.get("drive", "")
    search = request.GET.get("q", "")

    if status_filter:
        schedules = schedules.filter(status=status_filter)
    if drive_filter:
        schedules = schedules.filter(drive_id=drive_filter)
    if search:
        schedules = schedules.filter(
            Q(student__user__first_name__icontains=search)
            | Q(student__user__last_name__icontains=search)
            | Q(student__register_number__icontains=search)
        )

    if not _is_staff(user):
        student = _get_student(user)
        if student:
            schedules = schedules.filter(student=student)

    drives = PlacementDrive.objects.all()

    return render(
        request,
        "interviews/schedule_list.html",
        {
            "schedules": schedules,
            "drives": drives,
            "status_choices": InterviewSchedule.STATUS_CHOICES,
            "selected_status": status_filter,
            "selected_drive": drive_filter,
            "search_query": search,
        },
    )


@login_required
def interview_schedule_create(request):
    if not _is_placement_officer(request.user):
        return HttpResponseForbidden("Only placement officers can schedule interviews.")

    if request.method == "POST":
        form = InterviewScheduleForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Interview scheduled successfully.")
            return redirect("interviews:schedule_list")
    else:
        form = InterviewScheduleForm()
        drive_id = request.GET.get("drive")
        if drive_id:
            form.fields["round"].queryset = InterviewRound.objects.filter(drive_id=drive_id)
    return render(
        request, "interviews/schedule_form.html", {"form": form, "action": "Schedule"}
    )


@login_required
def interview_schedule_bulk_create(request):
    if not _is_placement_officer(request.user):
        return HttpResponseForbidden("Only placement officers can bulk-schedule interviews.")

    if request.method == "POST":
        form = BulkInterviewScheduleForm(request.POST)
        if form.is_valid():
            drive = form.cleaned_data["drive"]
            round_obj = form.cleaned_data["round"]
            scheduled_date = form.cleaned_data["scheduled_date"]
            scheduled_time = form.cleaned_data["scheduled_time"]
            venue = form.cleaned_data.get("venue", "")

            from students.models import Student
            eligible_students = Student.objects.filter(
                is_placement_eligible=True,
                placement_registrations__drive=drive,
            ).exclude(
                interview_results__round__drive=drive,
                interview_results__status__in=["SELECTED", "PENDING"],
            ).distinct()

            count = 0
            for student in eligible_students:
                _, created = InterviewSchedule.objects.get_or_create(
                    drive=drive,
                    student=student,
                    round=round_obj,
                    defaults={
                        "scheduled_date": scheduled_date,
                        "scheduled_time": scheduled_time,
                        "venue": venue,
                        "status": "SCHEDULED",
                    },
                )
                if created:
                    count += 1

            messages.success(request, f"Successfully scheduled {count} interview(s).")
            return redirect("interviews:schedule_list")
    else:
        form = BulkInterviewScheduleForm()

    return render(
        request,
        "interviews/bulk_schedule_form.html",
        {"form": form, "action": "Bulk Schedule"},
    )


# ---------------------------------------------------------------------------
# Interview Results
# ---------------------------------------------------------------------------

@login_required
def interview_result_list(request):
    results = InterviewResult.objects.select_related(
        "round", "round__drive", "student", "student__user"
    ).all()

    round_filter = request.GET.get("round", "")
    status_filter = request.GET.get("status", "")
    search = request.GET.get("q", "")

    if round_filter:
        results = results.filter(round_id=round_filter)
    if status_filter:
        results = results.filter(status=status_filter)
    if search:
        results = results.filter(
            Q(student__user__first_name__icontains=search)
            | Q(student__user__last_name__icontains=search)
            | Q(student__register_number__icontains=search)
        )

    rounds = InterviewRound.objects.select_related("drive").all()

    return render(
        request,
        "interviews/result_list.html",
        {
            "results": results,
            "rounds": rounds,
            "status_choices": InterviewResult.STATUS_CHOICES,
            "selected_round": round_filter,
            "selected_status": status_filter,
            "search_query": search,
        },
    )


@login_required
def interview_result_enter(request):
    if not _is_placement_officer(request.user):
        return HttpResponseForbidden("Only placement officers can enter results.")

    if request.method == "POST":
        bulk_form = BulkResultEntryForm(request.POST)
        if bulk_form.is_valid():
            round_obj = bulk_form.cleaned_data["round"]
            students_with_schedules = InterviewSchedule.objects.filter(
                round=round_obj,
                status__in=["SCHEDULED", "CONFIRMED", "COMPLETED"],
            ).select_related("student", "student__user")

            individual_forms = []
            for schedule in students_with_schedules:
                existing = InterviewResult.objects.filter(
                    round=round_obj, student=schedule.student
                ).first()

                prefix = f"student_{schedule.student.pk}"
                data = request.POST.copy()

                individual_form = IndividualResultForm(
                    data,
                    prefix=prefix,
                    initial={
                        "student_id": schedule.student.pk,
                        "marks_obtained": existing.marks_obtained if existing else None,
                        "status": existing.status if existing else "PENDING",
                        "remarks": existing.remarks if existing else "",
                        "interviewer_feedback": existing.interviewer_feedback if existing else "",
                    },
                )
                individual_forms.append((schedule.student, individual_form, prefix))

            if request.POST.get("confirm_entry"):
                saved_count = 0
                for student, iform, prefix in individual_forms:
                    if iform.is_valid():
                        InterviewResult.objects.update_or_create(
                            round=round_obj,
                            student=student,
                            defaults={
                                "marks_obtained": iform.cleaned_data.get("marks_obtained"),
                                "status": iform.cleaned_data["status"],
                                "remarks": iform.cleaned_data.get("remarks", ""),
                                "interviewer_feedback": iform.cleaned_data.get("interviewer_feedback", ""),
                            },
                        )
                        saved_count += 1
                messages.success(request, f"Results saved for {saved_count} student(s).")
                return redirect("interviews:result_list")

            return render(
                request,
                "interviews/result_enter.html",
                {
                    "bulk_form": bulk_form,
                    "individual_forms": individual_forms,
                    "round_obj": round_obj,
                    "status_choices": InterviewResult.STATUS_CHOICES,
                },
            )
    else:
        bulk_form = BulkResultEntryForm()

    return render(
        request,
        "interviews/result_enter.html",
        {
            "bulk_form": bulk_form,
            "individual_forms": [],
            "round_obj": None,
            "status_choices": InterviewResult.STATUS_CHOICES,
        },
    )


@login_required
def interview_result_update(request, pk):
    if not _is_placement_officer(request.user):
        return HttpResponseForbidden("Only placement officers can update results.")

    result = get_object_or_404(
        InterviewResult.objects.select_related("round", "student", "student__user"),
        pk=pk,
    )

    if request.method == "POST":
        form = InterviewResultForm(request.POST, instance=result)
        if form.is_valid():
            form.save()
            messages.success(request, "Result updated successfully.")
            return redirect("interviews:result_list")
    else:
        form = InterviewResultForm(instance=result)

    return render(
        request,
        "interviews/result_form.html",
        {"form": form, "result": result, "action": "Update"},
    )


# ---------------------------------------------------------------------------
# Student Interview History
# ---------------------------------------------------------------------------

@login_required
def student_interview_history(request):
    user = request.user
    student = _get_student(user)

    if student is None:
        messages.warning(request, "No student profile found.")
        return redirect("interviews:round_list")

    results = InterviewResult.objects.filter(student=student).select_related(
        "round", "round__drive"
    ).order_by("-created_at")

    schedules = InterviewSchedule.objects.filter(student=student).select_related(
        "round", "round__drive"
    ).order_by("-scheduled_date")

    mock_interviews = MockInterview.objects.filter(student=student).order_by("-date")

    return render(
        request,
        "interviews/student_history.html",
        {
            "results": results,
            "schedules": schedules,
            "mock_interviews": mock_interviews,
            "student": student,
        },
    )


# ---------------------------------------------------------------------------
# Mock Interviews
# ---------------------------------------------------------------------------

@login_required
def mock_interview_list(request):
    user = request.user

    if _is_staff(user):
        mock_interviews = MockInterview.objects.select_related(
            "student", "student__user"
        ).all()
    else:
        student = _get_student(user)
        if student:
            mock_interviews = MockInterview.objects.filter(
                student=student
            ).select_related("student", "student__user")
        else:
            mock_interviews = MockInterview.objects.none()

    search = request.GET.get("q", "")
    if search:
        mock_interviews = mock_interviews.filter(
            Q(student__user__first_name__icontains=search)
            | Q(student__user__last_name__icontains=search)
            | Q(title__icontains=search)
        )

    return render(
        request,
        "interviews/mock_list.html",
        {"mock_interviews": mock_interviews, "search_query": search},
    )


@login_required
def mock_interview_create(request):
    if not _is_staff(request.user):
        return HttpResponseForbidden("Only staff can create mock interviews.")

    if request.method == "POST":
        form = MockInterviewForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Mock interview created successfully.")
            return redirect("interviews:mock_list")
    else:
        form = MockInterviewForm()
    return render(
        request, "interviews/mock_form.html", {"form": form, "action": "Create"}
    )


@login_required
def mock_interview_update(request, pk):
    mock_obj = get_object_or_404(MockInterview, pk=pk)
    user = request.user
    student = _get_student(user)

    if not _is_staff(user) and mock_obj.student != student:
        return HttpResponseForbidden("You do not have permission to edit this record.")

    if request.method == "POST":
        form = MockInterviewForm(request.POST, instance=mock_obj)
        if form.is_valid():
            form.save()
            messages.success(request, "Mock interview updated successfully.")
            return redirect("interviews:mock_list")
    else:
        form = MockInterviewForm(instance=mock_obj)

    return render(
        request, "interviews/mock_form.html", {"form": form, "action": "Update"}
    )
