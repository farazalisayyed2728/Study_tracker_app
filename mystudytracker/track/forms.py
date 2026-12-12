from django import forms
from django.utils import timezone

from .models import (
    CareerGoal,
    DailyLog,
    EnglishPracticeLog,
    JobApplication,
    JobSearchEntry,
    StudyGoal,
)


class StudyGoalForm(forms.ModelForm):
    class Meta:
        model = StudyGoal
        fields = ['title', 'start_date', 'end_date']
        widgets = {
            'title': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Backend - Start'}
            ),
            'start_date': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}
            ),
            'end_date': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}
            ),
        }

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        if start_date and end_date and end_date < start_date:
            self.add_error('end_date', 'End date must be on or after the start date.')
        return cleaned_data


class DailyLogForm(forms.ModelForm):
    class Meta:
        model = DailyLog
        fields = [
            'morning_done',
            'morning_not_studied',
            'morning_hours',
            'evening_done',
            'evening_not_studied',
            'evening_hours',
            'github_pushed',
            'github_link',
        ]
        widgets = {
            'morning_done': forms.CheckboxInput(
                attrs={'class': 'form-check-input study-checkbox'}
            ),
            'morning_hours': forms.NumberInput(
                attrs={'class': 'form-control', 'step': '0.5', 'min': '0'}
            ),
            'morning_not_studied': forms.CheckboxInput(
                attrs={'class': 'form-check-input'}
            ),
            'evening_done': forms.CheckboxInput(
                attrs={'class': 'form-check-input study-checkbox'}
            ),
            'evening_hours': forms.NumberInput(
                attrs={'class': 'form-control', 'step': '0.5', 'min': '0'}
            ),
            'evening_not_studied': forms.CheckboxInput(
                attrs={'class': 'form-check-input'}
            ),
            'github_pushed': forms.CheckboxInput(
                attrs={'class': 'form-check-input'}
            ),
            'github_link': forms.URLInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'https://github.com/...'
                }
            ),
        }


class CareerGoalForm(forms.ModelForm):
    month = forms.DateField(
        input_formats=['%Y-%m'],
        widget=forms.DateInput(
            format='%Y-%m',
            attrs={'class': 'form-control', 'type': 'month'}
        )
    )

    class Meta:
        model = CareerGoal
        fields = ['month', 'english_daily_target']
        widgets = {
            'english_daily_target': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'min': '1',
                    'max': '1440',
                    'step': '1'
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound and not self.instance.pk:
            self.initial.setdefault(
                'month',
                timezone.localdate().replace(day=1).strftime('%Y-%m')
            )
        self.initial.setdefault('english_daily_target', 60)

    def clean_month(self):
        return self.cleaned_data['month'].replace(day=1)


class JobSearchForm(forms.ModelForm):
    class Meta:
        model = JobSearchEntry
        fields = ['notes']
        widgets = {
            'notes': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Role, site, or search note (optional)'
                }
            ),
        }


class JobApplicationForm(forms.ModelForm):
    class Meta:
        model = JobApplication
        fields = ['company', 'role']
        widgets = {
            'company': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Company'}
            ),
            'role': forms.TextInput(
                attrs={'class': 'form-control', 'placeholder': 'Job title'}
            ),
        }


class JobApplicationStatusForm(forms.ModelForm):
    class Meta:
        model = JobApplication
        fields = ['status', 'response_notes']
        widgets = {
            'status': forms.Select(attrs={'class': 'form-control'}),
            'response_notes': forms.TextInput(
                attrs={
                    'class': 'form-control',
                    'placeholder': 'Response or interview notes'
                }
            ),
        }


class EnglishPracticeForm(forms.ModelForm):
    class Meta:
        model = EnglishPracticeLog
        fields = ['date', 'minutes']
        widgets = {
            'date': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'}
            ),
            'minutes': forms.NumberInput(
                attrs={
                    'class': 'form-control',
                    'min': '0',
                    'max': '1440',
                    'step': '1'
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound and not self.instance.pk:
            self.initial.setdefault('date', timezone.localdate())
            self.initial.setdefault('minutes', 60)
