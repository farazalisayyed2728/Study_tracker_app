import json
from datetime import date, timedelta

from django.contrib.auth.models import User
from django.template.loader import get_template
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import CareerGoalForm, DailyLogForm, StudyGoalForm
from .models import CareerGoal, DailyLog, EnglishPracticeLog, JobApplication, JobSearchEntry, StudyGoal


class StudyGoalFormTests(TestCase):
    def test_end_date_cannot_precede_start_date(self):
        form = StudyGoalForm(data={
            'title': 'Learn Django',
            'start_date': '2026-05-02',
            'end_date': '2026-05-01',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('end_date', form.errors)


class DailyLogFormTests(TestCase):
    def test_a_session_cannot_be_studied_and_a_rest_day(self):
        form = DailyLogForm(data={
            'morning_done': 'on',
            'morning_not_studied': 'on',
            'morning_hours': '1.0',
            'evening_hours': '0.0',
        })

        self.assertFalse(form.is_valid())
        self.assertIn('morning_not_studied', form.errors)


class CareerGoalFormTests(TestCase):
    def test_month_is_normalized_and_english_target_defaults_to_one_hour(self):
        form = CareerGoalForm(data={
            'month': '2026-05',
            'english_daily_target': '60',
        })

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['month'], date(2026, 5, 1))

    def test_new_goal_form_defaults_to_sixty_minutes(self):
        self.assertEqual(CareerGoalForm().initial['english_daily_target'], 60)


class CareerGoalViewTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='faraz', password='test-password')
        self.goal = CareerGoal.objects.create(
            user=self.user,
            month=timezone.localdate().replace(day=1),
        )
        self.client.force_login(self.user)

    def test_create_career_goal_uses_separate_monthly_record(self):
        creator = User.objects.create_user(username='creator', password='test-password')
        self.client.force_login(creator)
        response = self.client.post(
            reverse('create_career_goal'),
            {
                'month': timezone.localdate().strftime('%Y-%m'),
                'english_daily_target': '60',
            },
        )

        created_goal = CareerGoal.objects.get(user=creator)
        self.assertRedirects(
            response,
            reverse('career_goal_detail', args=[created_goal.id])
        )
        self.assertEqual(created_goal.english_daily_target, 60)
        self.assertFalse(StudyGoal.objects.filter(user=creator).exists())

    def test_career_goal_page_is_separate_and_renders(self):
        response = self.client.get(
            reverse('career_goal_detail', args=[self.goal.id])
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Job searches')
        self.assertContains(response, 'English practice')

    def test_monthly_goal_rejects_duplicate_month(self):
        response = self.client.post(
            reverse('create_career_goal'),
            {
                'month': self.goal.month.strftime('%Y-%m'),
                'english_daily_target': '60',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'already have a career goal')
        self.assertEqual(CareerGoal.objects.filter(user=self.user).count(), 1)

    def test_job_search_records_a_timestamp(self):
        response = self.client.post(
            reverse('add_job_search', args=[self.goal.id]),
            {'notes': 'Frontend roles'},
        )

        self.assertRedirects(
            response,
            reverse('career_goal_detail', args=[self.goal.id])
        )
        entry = JobSearchEntry.objects.get(goal=self.goal)
        self.assertLess((timezone.now() - entry.searched_at).total_seconds(), 10)

    def test_application_response_and_selection_are_tracked(self):
        application = JobApplication.objects.create(
            goal=self.goal,
            company='Example Co',
            role='Developer',
        )

        response = self.client.post(
            reverse('update_job_application', args=[application.id]),
            {'status': JobApplication.Status.SELECTED, 'response_notes': 'Offer received'},
        )

        self.assertRedirects(
            response,
            reverse('career_goal_detail', args=[self.goal.id])
        )
        application.refresh_from_db()
        self.assertEqual(application.status, JobApplication.Status.SELECTED)
        self.assertEqual(application.response_notes, 'Offer received')
        self.assertIsNotNone(application.responded_at)

        detail_response = self.client.get(
            reverse('career_goal_detail', args=[self.goal.id])
        )
        self.assertContains(detail_response, 'Offer received')
        self.assertContains(detail_response, 'Selected')

        self.client.post(
            reverse('update_job_application', args=[application.id]),
            {'status': JobApplication.Status.REJECTED, 'response_notes': 'Not selected'},
        )
        application.refresh_from_db()
        self.assertEqual(application.status, JobApplication.Status.REJECTED)
        self.assertEqual(application.response_notes, 'Not selected')

    def test_english_entry_updates_once_per_day(self):
        practice_date = timezone.localdate()
        url = reverse('log_english_practice', args=[self.goal.id])

        self.client.post(url, {'date': practice_date.isoformat(), 'minutes': 35})
        self.client.post(url, {'date': practice_date.isoformat(), 'minutes': 60})

        self.assertEqual(EnglishPracticeLog.objects.filter(goal=self.goal).count(), 1)
        self.assertEqual(
            EnglishPracticeLog.objects.get(goal=self.goal).minutes,
            60
        )

    def test_user_cannot_open_another_users_career_goal(self):
        other_user = User.objects.create_user(username='other', password='test-password')
        other_goal = CareerGoal.objects.create(
            user=other_user,
            month=timezone.localdate().replace(day=1),
        )

        response = self.client.get(
            reverse('career_goal_detail', args=[other_goal.id])
        )

        self.assertEqual(response.status_code, 404)


class ToggleLogStatusTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='faraz', password='test-password')
        self.goal = StudyGoal.objects.create(
            user=self.user,
            title='Learn Django',
            start_date=date.today(),
            end_date=date.today() + timedelta(days=1),
        )
        self.log = DailyLog.objects.create(
            goal=self.goal,
            date=date.today(),
            morning_done=True,
        )
        self.client.force_login(self.user)
        self.url = reverse('toggle_log_status', args=[self.log.id])

    def test_marking_rest_day_clears_studied_status(self):
        response = self.client.post(
            self.url,
            data=json.dumps({'field': 'morning_not_studied', 'value': True}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 200)
        self.log.refresh_from_db()
        self.assertTrue(self.log.morning_not_studied)
        self.assertFalse(self.log.morning_done)

    def test_toggle_rejects_non_boolean_values(self):
        response = self.client.post(
            self.url,
            data=json.dumps({'field': 'morning_done', 'value': 'false'}),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

    def test_toggle_rejects_non_object_json(self):
        response = self.client.post(
            self.url,
            data=json.dumps(['morning_done', True]),
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 400)

class TemplateCompilationTests(TestCase):
    def test_workspace_templates_compile(self):
        for template_name in (
            'track/base.html',
            'track/dashboard.html',
            'track/goal_detail.html',
            'track/create_goal.html',
            'track/create_career_goal.html',
            'track/career_goal_detail.html',
            'registration/login.html',
        ):
            with self.subTest(template=template_name):
                self.assertIsNotNone(get_template(template_name))
