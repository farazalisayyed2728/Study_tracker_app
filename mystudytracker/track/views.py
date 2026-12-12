from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Count, Sum
from django.utils import timezone

from datetime import timedelta
import json

from .models import CareerGoal, StudyGoal, DailyLog, EnglishPracticeLog, JobApplication
from .forms import (
    CareerGoalForm,
    DailyLogForm,
    EnglishPracticeForm,
    JobApplicationForm,
    JobApplicationStatusForm,
    JobSearchForm,
    StudyGoalForm,
)


@login_required
def dashboard(request):
    goals = StudyGoal.objects.filter(
        user=request.user,
        is_active=True
    ).prefetch_related('daily_logs')
    career_goals = CareerGoal.objects.filter(user=request.user).annotate(
        search_count=Count('search_entries', distinct=True),
        application_count=Count('applications', distinct=True),
    )

    return render(
        request,
        'track/dashboard.html',
        {'goals': goals, 'career_goals': career_goals}
    )


@login_required
def goal_detail(request, goal_id):
    goal = get_object_or_404(
        StudyGoal,
        id=goal_id,
        user=request.user
    )

    # Auto-populate missing days
    current_date = goal.start_date

    while current_date <= goal.end_date:
        DailyLog.objects.get_or_create(
            goal=goal,
            date=current_date
        )

        current_date += timedelta(days=1)

    logs = goal.daily_logs.all().order_by('date')

    return render(
        request,
        'track/goal_detail.html',
        {
            'goal': goal,
            'logs': logs
        }
    )


@login_required
@require_POST
def update_log(request, log_id):
    log = get_object_or_404(
        DailyLog,
        id=log_id,
        goal__user=request.user
    )

    form = DailyLogForm(
        request.POST,
        instance=log
    )

    if form.is_valid():
        form.save()
    else:
        messages.error(request, 'Please correct the invalid study log values.')

    return redirect(
        'home_detail',
        goal_id=log.goal.id
    )


@login_required
def create_goal(request):
    if request.method == 'POST':
        form = StudyGoalForm(request.POST)

        if form.is_valid():
            goal = form.save(commit=False)
            goal.user = request.user
            goal.save()

            return redirect('dashboard')

    else:
        form = StudyGoalForm()

    return render(
        request,
        'track/create_goal.html',
        {'form': form}
    )


@login_required
def create_career_goal(request):
    if request.method == 'POST':
        form = CareerGoalForm(request.POST)
        if form.is_valid():
            month = form.cleaned_data['month']
            if CareerGoal.objects.filter(user=request.user, month=month).exists():
                form.add_error('month', 'You already have a career goal for this month.')
            else:
                goal = form.save(commit=False)
                goal.user = request.user
                goal.save()
                messages.success(request, 'Your monthly career goal is ready.')
                return redirect('career_goal_detail', goal_id=goal.id)
    else:
        form = CareerGoalForm()

    return render(request, 'track/create_career_goal.html', {'form': form})


@login_required
def career_goal_detail(request, goal_id):
    goal = get_object_or_404(CareerGoal, id=goal_id, user=request.user)
    english_logs = goal.english_logs.all()
    month_end = (goal.month.replace(day=28) + timedelta(days=4)).replace(day=1)
    english_logs = english_logs.filter(date__gte=goal.month, date__lt=month_end)
    english_minutes = english_logs.aggregate(total=Sum('minutes'))['total'] or 0
    english_days_met = english_logs.filter(
        minutes__gte=goal.english_daily_target
    ).count()

    return render(
        request,
        'track/career_goal_detail.html',
        {
            'goal': goal,
            'search_entries': goal.search_entries.all(),
            'applications': goal.applications.all(),
            'english_logs': english_logs,
            'english_minutes': english_minutes,
            'english_days_met': english_days_met,
            'search_form': JobSearchForm(),
            'application_form': JobApplicationForm(),
            'english_form': EnglishPracticeForm(),
            'can_log_activities': goal.month == timezone.localdate().replace(day=1),
        }
    )


def _show_form_errors(request, form):
    for field_errors in form.errors.values():
        for error in field_errors:
            messages.error(request, error)


@login_required
@require_POST
def add_job_search(request, goal_id):
    goal = get_object_or_404(CareerGoal, id=goal_id, user=request.user)
    if goal.month != timezone.localdate().replace(day=1):
        messages.error(request, 'Searches can only be logged for the current month.')
        return redirect('career_goal_detail', goal_id=goal.id)

    form = JobSearchForm(request.POST)
    if form.is_valid():
        entry = form.save(commit=False)
        entry.goal = goal
        entry.save()
        messages.success(request, 'Job search logged with its timestamp.')
    else:
        _show_form_errors(request, form)
    return redirect('career_goal_detail', goal_id=goal.id)


@login_required
@require_POST
def add_job_application(request, goal_id):
    goal = get_object_or_404(CareerGoal, id=goal_id, user=request.user)
    if goal.month != timezone.localdate().replace(day=1):
        messages.error(request, 'Applications can only be logged for the current month.')
        return redirect('career_goal_detail', goal_id=goal.id)

    form = JobApplicationForm(request.POST)
    if form.is_valid():
        application = form.save(commit=False)
        application.goal = goal
        application.save()
        messages.success(request, 'Application added.')
    else:
        _show_form_errors(request, form)
    return redirect('career_goal_detail', goal_id=goal.id)


@login_required
@require_POST
def update_job_application(request, application_id):
    application = get_object_or_404(
        JobApplication,
        id=application_id,
        goal__user=request.user
    )
    form = JobApplicationStatusForm(request.POST, instance=application)
    if form.is_valid():
        form.save()
        messages.success(request, 'Application status updated.')
    else:
        _show_form_errors(request, form)
    return redirect('career_goal_detail', goal_id=application.goal_id)


@login_required
@require_POST
def log_english_practice(request, goal_id):
    goal = get_object_or_404(CareerGoal, id=goal_id, user=request.user)
    if goal.month != timezone.localdate().replace(day=1):
        messages.error(request, 'Practice can only be logged for the current month.')
        return redirect('career_goal_detail', goal_id=goal.id)

    form = EnglishPracticeForm(request.POST)
    if form.is_valid():
        practice_date = form.cleaned_data['date']
        month_end = (goal.month.replace(day=28) + timedelta(days=4)).replace(day=1)
        if practice_date > timezone.localdate():
            form.add_error('date', 'Practice date cannot be in the future.')
        elif not goal.month <= practice_date < month_end:
            form.add_error('date', 'Choose a date in this goal month.')
        else:
            EnglishPracticeLog.objects.update_or_create(
                goal=goal,
                date=practice_date,
                defaults={'minutes': form.cleaned_data['minutes']}
            )
            messages.success(request, 'English practice logged.')
            return redirect('career_goal_detail', goal_id=goal.id)
    _show_form_errors(request, form)
    return redirect('career_goal_detail', goal_id=goal.id)


@login_required
@require_POST
def toggle_log_status(request, log_id):

    try:
        log = DailyLog.objects.get(
            id=log_id,
            goal__user=request.user
        )

        data = json.loads(request.body)
        if not isinstance(data, dict):
            return JsonResponse({
                'status': 'error',
                'message': 'JSON object required'
            }, status=400)

        # Supported fields
        field_name = data.get('field')
        value = data.get('value')

        if field_name in [
            'morning_done',
            'morning_not_studied',
            'evening_done',
            'evening_not_studied',
            'github_pushed'
        ]:
            if not isinstance(value, bool):
                return JsonResponse({
                    'status': 'error',
                    'message': 'Boolean value required'
                }, status=400)

            setattr(
                log,
                field_name,
                value
            )

            if value and field_name in ('morning_done', 'morning_not_studied'):
                paired_field = (
                    'morning_not_studied'
                    if field_name == 'morning_done'
                    else 'morning_done'
                )
                setattr(log, paired_field, False)
            elif value and field_name in ('evening_done', 'evening_not_studied'):
                paired_field = (
                    'evening_not_studied'
                    if field_name == 'evening_done'
                    else 'evening_done'
                )
                setattr(log, paired_field, False)

            log.save()

            return JsonResponse({
                'status': 'success',
                'message': 'Database Updated!'
            })

        return JsonResponse({
            'status': 'error',
            'message': 'Invalid field'
        }, status=400)

    except DailyLog.DoesNotExist:

        return JsonResponse({
            'status': 'error',
            'message': 'Log not found'
        }, status=404)

    except json.JSONDecodeError:

        return JsonResponse({
            'status': 'error',
            'message': 'Invalid JSON'
        }, status=400)
