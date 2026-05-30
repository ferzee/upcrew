from datetime import datetime, time

from django import forms
from django.utils import timezone

from .models import Challenge, ChallengeParticipation


class ChallengeForm(forms.ModelForm):
    due_at = forms.DateField(
        required=False,
        label='Due date',
        widget=forms.DateInput(attrs={'type': 'date'}),
    )

    class Meta:
        model = Challenge
        fields = [
            'title',
            'description',
            'visibility',
            'target_value',
            'target_unit',
        ]
        labels = {
            'target_value': 'Target number',
            'target_unit': 'Target unit',
        }
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'target_value': forms.NumberInput(attrs={'min': 1}),
            'target_unit': forms.TextInput(attrs={'placeholder': 'pages, days, km'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.due_at:
            self.fields['due_at'].initial = timezone.localtime(
                self.instance.due_at,
            ).date()

        if not self.instance.pk:
            self.initial['target_unit'] = ''

    def save(self, commit=True):
        challenge = super().save(commit=False)
        due_date = self.cleaned_data.get('due_at')
        challenge.due_at = None

        if due_date:
            challenge.due_at = timezone.make_aware(
                datetime.combine(due_date, time.max),
            )

        if commit:
            challenge.save()

        return challenge


class ChallengeProgressForm(forms.ModelForm):
    class Meta:
        model = ChallengeParticipation
        fields = ['status', 'progress', 'result_metric', 'result_summary']
        labels = {
            'result_metric': 'Result metric',
            'result_summary': 'Result notes',
        }
        widgets = {
            'progress': forms.NumberInput(attrs={'min': 0, 'max': 100}),
            'result_summary': forms.Textarea(attrs={'rows': 4}),
        }

    def save(self, commit=True):
        participation = super().save(commit=False)

        if participation.status == ChallengeParticipation.Status.COMPLETED:
            participation.progress = 100
            if not participation.completed_at:
                participation.completed_at = timezone.now()
        else:
            participation.completed_at = None

        if commit:
            participation.save()

        return participation
