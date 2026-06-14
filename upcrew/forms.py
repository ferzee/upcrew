from datetime import datetime, time

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.utils import timezone

from .models import Challenge, ChallengeParticipation, User


class SignUpForm(UserCreationForm):
    display_name = forms.CharField(
        max_length=120,
        required=False,
        label='Display name',
        help_text='The name others will see. Defaults to your username.',
        widget=forms.TextInput(attrs={'placeholder': 'e.g. Sarah Chen'}),
    )
    email = forms.EmailField(
        required=False,
        label='Email',
        widget=forms.EmailInput(attrs={'placeholder': 'you@example.com'}),
    )

    class Meta:
        model = User
        fields = ['username', 'display_name', 'email', 'password1', 'password2']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['username'].widget.attrs['placeholder'] = 'e.g. sarahchen'
        self.fields['username'].help_text = 'Letters, digits, and @/./+/-/_ only.'
        self.fields['password1'].widget.attrs['placeholder'] = '••••••••'
        self.fields['password2'].widget.attrs['placeholder'] = '••••••••'
        self.fields['password1'].help_text = 'At least 8 characters.'
        self.fields['password2'].help_text = ''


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


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['display_name', 'email', 'bio', 'avatar_url']
        labels = {
            'display_name': 'Display name',
            'avatar_url': 'Avatar URL',
        }
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3, 'placeholder': 'A few words about you and your goals.'}),
            'avatar_url': forms.URLInput(attrs={'placeholder': 'https://example.com/photo.jpg'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['display_name'].widget.attrs['placeholder'] = 'e.g. Sarah Chen'
        self.fields['display_name'].required = False
        self.fields['email'].widget.attrs['placeholder'] = 'you@example.com'
        self.fields['email'].required = False
        self.fields['bio'].required = False
        self.fields['avatar_url'].required = False


class ChallengeProgressForm(forms.ModelForm):
    class Meta:
        model = ChallengeParticipation
        fields = ['progress', 'result_metric', 'result_summary']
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

        if commit:
            participation.save()

        return participation
