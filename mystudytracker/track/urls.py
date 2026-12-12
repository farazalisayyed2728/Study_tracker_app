from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('goal/new/', views.create_goal, name='create_goal'),
    path('career-goal/new/', views.create_career_goal, name='create_career_goal'),
    path('career-goal/<int:goal_id>/', views.career_goal_detail, name='career_goal_detail'),
    path('career-goal/<int:goal_id>/search/', views.add_job_search, name='add_job_search'),
    path('career-goal/<int:goal_id>/application/', views.add_job_application, name='add_job_application'),
    path('career-goal/<int:goal_id>/english/', views.log_english_practice, name='log_english_practice'),
    path('career-application/<int:application_id>/update/', views.update_job_application, name='update_job_application'),
    path('home/<int:goal_id>/', views.goal_detail, name='home_detail'),
    path('track/<int:log_id>/update/', views.update_log, name='track_log'),
    path('api/log/<int:log_id>/toggle/', views.toggle_log_status, name='toggle_log_status'),
]