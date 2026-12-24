from django.urls import path

from . import views

app_name = "contact"

urlpatterns = [
    path("", views.contact, name="form"),
    path("wyslano/", views.sent, name="sent"),
    path("regulamin/", views.terms, name="terms"),
]
