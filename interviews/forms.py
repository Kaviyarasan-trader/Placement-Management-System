from django import forms

from .models import InterviewResult, InterviewRound, InterviewSchedule, MockInterview


class InterviewRoundForm(forms.ModelForm):
    class Meta:
        model = InterviewRound
        fields = [
            "drive",
            "name",
            "round_type",
            "description",
            "date",
            "start_time",
            "end_time",
            "venue",
            "interviewer_name",
            "interviewer_designation",
            "max_marks",
            "passing_marks",
            "instructions",
        ]
        widgets = {
            "drive": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Round name"}
            ),
            "round_type": forms.Select(attrs={"class": "form-select"}),
            "description": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "start_time": forms.TimeInput(
                attrs={"class": "form-control", "type": "time"}
            ),
            "end_time": forms.TimeInput(
                attrs={"class": "form-control", "type": "time"}
            ),
            "venue": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Venue"}
            ),
            "interviewer_name": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Interviewer Name"}
            ),
            "interviewer_designation": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Designation"}
            ),
            "max_marks": forms.NumberInput(
                attrs={"class": "form-control", "min": "1"}
            ),
            "passing_marks": forms.NumberInput(
                attrs={"class": "form-control", "min": "0"}
            ),
            "instructions": forms.Textarea(
                attrs={"class": "form-control", "rows": 4}
            ),
        }


class InterviewScheduleForm(forms.ModelForm):
    class Meta:
        model = InterviewSchedule
        fields = [
            "drive",
            "student",
            "round",
            "scheduled_date",
            "scheduled_time",
            "venue",
            "status",
        ]
        widgets = {
            "drive": forms.Select(attrs={"class": "form-select"}),
            "student": forms.Select(attrs={"class": "form-select"}),
            "round": forms.Select(attrs={"class": "form-select"}),
            "scheduled_date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "scheduled_time": forms.TimeInput(
                attrs={"class": "form-control", "type": "time"}
            ),
            "venue": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Venue"}
            ),
            "status": forms.Select(attrs={"class": "form-select"}),
        }


class BulkInterviewScheduleForm(forms.Form):
    drive = forms.ModelChoiceField(
        queryset=None,
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Placement Drive",
    )
    round = forms.ModelChoiceField(
        queryset=None,
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Interview Round",
    )
    scheduled_date = forms.DateField(
        widget=forms.DateInput(attrs={"class": "form-control", "type": "date"}),
        label="Scheduled Date",
    )
    scheduled_time = forms.TimeField(
        widget=forms.TimeInput(attrs={"class": "form-control", "type": "time"}),
        label="Scheduled Time",
    )
    venue = forms.CharField(
        max_length=300,
        widget=forms.TextInput(attrs={"class": "form-control", "placeholder": "Venue"}),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        from placements.models import PlacementDrive
        self.fields["drive"].queryset = PlacementDrive.objects.all()
        self.fields["round"].queryset = InterviewRound.objects.all()

    def clean(self):
        cleaned_data = super().clean()
        drive = cleaned_data.get("drive")
        round_obj = cleaned_data.get("round")
        if drive and round_obj and round_obj.drive != drive:
            raise forms.ValidationError("The selected round does not belong to the chosen drive.")
        return cleaned_data


class InterviewResultForm(forms.ModelForm):
    class Meta:
        model = InterviewResult
        fields = [
            "round",
            "student",
            "marks_obtained",
            "status",
            "remarks",
            "interviewer_feedback",
            "time_taken",
        ]
        widgets = {
            "round": forms.Select(attrs={"class": "form-select"}),
            "student": forms.Select(attrs={"class": "form-select"}),
            "marks_obtained": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0"}
            ),
            "status": forms.Select(attrs={"class": "form-select"}),
            "remarks": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "interviewer_feedback": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "time_taken": forms.TimeInput(
                attrs={"class": "form-control", "type": "time"},
                format="%H:%M",
            ),
        }


class BulkResultEntryForm(forms.Form):
    round = forms.ModelChoiceField(
        queryset=None,
        widget=forms.Select(attrs={"class": "form-select"}),
        label="Interview Round",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["round"].queryset = InterviewRound.objects.all()

    def clean_round(self):
        round_obj = self.cleaned_data.get("round")
        if round_obj and round_obj.date > __import__("datetime").date.today():
            raise forms.ValidationError("Cannot enter results for a future round.")
        return round_obj


class IndividualResultForm(forms.Form):
    student_id = forms.IntegerField(widget=forms.HiddenInput())
    marks_obtained = forms.DecimalField(
        max_digits=7,
        decimal_places=2,
        required=False,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "step": "0.01", "min": "0"}
        ),
    )
    status = forms.ChoiceField(
        choices=InterviewResult.STATUS_CHOICES,
        widget=forms.Select(attrs={"class": "form-select form-select-sm"}),
    )
    remarks = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control form-control-sm", "placeholder": "Remarks"}
        ),
    )
    interviewer_feedback = forms.CharField(
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control form-control-sm", "placeholder": "Interviewer feedback"}
        ),
    )


class MockInterviewForm(forms.ModelForm):
    class Meta:
        model = MockInterview
        fields = [
            "student",
            "title",
            "interview_type",
            "conducted_by",
            "date",
            "duration_minutes",
            "score",
            "feedback",
            "strengths",
            "areas_to_improve",
        ]
        widgets = {
            "student": forms.Select(attrs={"class": "form-select"}),
            "title": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Title"}
            ),
            "interview_type": forms.Select(attrs={"class": "form-select"}),
            "conducted_by": forms.TextInput(
                attrs={"class": "form-control", "placeholder": "Conducted by"}
            ),
            "date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
            "duration_minutes": forms.NumberInput(
                attrs={"class": "form-control", "min": "1"}
            ),
            "score": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01", "min": "0", "max": "100"}
            ),
            "feedback": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "strengths": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
            "areas_to_improve": forms.Textarea(
                attrs={"class": "form-control", "rows": 3}
            ),
        }
