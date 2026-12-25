from django.urls import path

from . import views

app_name = "students"

urlpatterns = [
    path("", views.account, name="account"),
    path("logowanie/", views.sign_in, name="login"),
    path("haslo/", views.change_password, name="password"),
    path("wyloguj/", views.sign_out, name="logout"),
    path("wylogowano/", views.signed_out, name="signed_out"),
    path("dane/", views.data_notice, name="data_notice"),
]
