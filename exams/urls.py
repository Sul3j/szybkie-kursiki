from django.urls import path

from . import views

app_name = "exams"

urlpatterns = [
    path("", views.exam_list, name="list"),
    path("<slug:slug>/", views.exam_detail, name="detail"),
    path("<slug:slug>/pobierz/", views.exam_download, name="download"),
    path("<slug:slug>/oddaj/", views.exam_submit, name="submit"),
]
