from django.urls import path

from . import api

urlpatterns = [
    path("me", api.me, name="student_api_me"),
    path("progress", api.progress, name="student_api_progress"),
    path("events", api.events, name="student_api_events"),
    path("logout", api.end_session, name="student_api_logout"),
]
