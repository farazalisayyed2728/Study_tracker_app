from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.core.exceptions import ValidationError
from django.utils import timezone

class StudyGoal(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='study_goals')
    title = models.CharField(max_length=200, help_text="e.g., Backend - Start")
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.user.username})"

    @property
    def total_hours(self):
        logs = self.daily_logs.all()
        return sum(log.morning_hours + log.evening_hours for log in logs)


class DailyLog(models.Model):
    goal = models.ForeignKey(
        StudyGoal,
        on_delete=models.CASCADE,
        related_name='daily_logs'
    )
    date = models.DateField()

    # Morning Session
    morning_done = models.BooleanField(default=False)
    morning_not_studied = models.BooleanField(default=False)
    morning_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=0.0,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(24.0)
        ]
    )

    # Evening Session
    evening_done = models.BooleanField(default=False)
    evening_not_studied = models.BooleanField(default=False)
    evening_hours = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=0.0,
        validators=[
            MinValueValidator(0.0),
            MaxValueValidator(24.0)
        ]
    )

    # Integration / Tracking
    github_link = models.URLField(
        max_length=500,
        blank=True,
        null=True,
        help_text="GitHub commit/repo link"
    )
    github_pushed = models.BooleanField(default=False)

    class Meta:
        unique_together = ('goal', 'date')
        ordering = ['date']

    def __str__(self):
        return f"{self.goal.title} - {self.date}"

    def clean(self):
        super().clean()
        for session in ('morning', 'evening'):
            if getattr(self, f'{session}_done') and getattr(
                self, f'{session}_not_studied'
            ):
                raise ValidationError({
                    f'{session}_not_studied':
                    'A session cannot be marked both studied and not studied.'
                })


class CareerGoal(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='career_goals'
    )
    month = models.DateField()
    english_daily_target = models.PositiveSmallIntegerField(
        default=60,
        validators=[MinValueValidator(1), MaxValueValidator(1440)]
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-month']
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'month'],
                name='unique_career_goal_user_month'
            )
        ]

    def __str__(self):
        return f"Career goal - {self.month:%B %Y} ({self.user.username})"


class JobSearchEntry(models.Model):
    goal = models.ForeignKey(
        CareerGoal,
        on_delete=models.CASCADE,
        related_name='search_entries'
    )
    searched_at = models.DateTimeField(auto_now_add=True)
    notes = models.CharField(max_length=240, blank=True)

    class Meta:
        ordering = ['-searched_at']

    def __str__(self):
        return f"Job search - {self.searched_at:%Y-%m-%d %H:%M}"


class JobApplication(models.Model):
    class Status(models.TextChoices):
        APPLIED = 'applied', 'Applied'
        RESPONSE_RECEIVED = 'response_received', 'Response received'
        SELECTED = 'selected', 'Selected'
        REJECTED = 'rejected', 'Rejected'

    goal = models.ForeignKey(
        CareerGoal,
        on_delete=models.CASCADE,
        related_name='applications'
    )
    company = models.CharField(max_length=160)
    role = models.CharField(max_length=160)
    applied_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.APPLIED
    )
    response_notes = models.TextField(blank=True)
    responded_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-applied_at']

    def save(self, *args, **kwargs):
        if self.status == self.Status.APPLIED:
            self.responded_at = None
        elif self.responded_at is None:
            self.responded_at = timezone.now()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.role} - {self.company}"


class EnglishPracticeLog(models.Model):
    goal = models.ForeignKey(
        CareerGoal,
        on_delete=models.CASCADE,
        related_name='english_logs'
    )
    date = models.DateField()
    minutes = models.PositiveSmallIntegerField(
        default=60,
        validators=[MaxValueValidator(1440)]
    )

    class Meta:
        ordering = ['-date']
        constraints = [
            models.UniqueConstraint(
                fields=['goal', 'date'],
                name='unique_english_practice_goal_date'
            )
        ]

    def __str__(self):
        return f"English practice - {self.date:%Y-%m-%d} ({self.minutes} min)"