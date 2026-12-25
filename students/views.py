from urllib.parse import urlencode, urlsplit

from django.conf import settings
from django.contrib.auth import authenticate, logout, update_session_auth_hash
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_POST, require_safe

from main_app import seo

from . import sessions, throttle
from .forms import LoginForm, PasswordForm
from .tools import origins, tool_for_origin, tool_name


def safe_next(request):
    """Adres powrotu: ścieżka na tej stronie albo dokładnie domena podłączonego narzędzia. Inaczej pusty."""
    url = (request.POST if request.method == "POST" else request.GET).get("next", "")
    if len(url) > 2000:
        return ""
    if url.startswith("/"):
        return url if url_has_allowed_host_and_scheme(url, allowed_hosts=None) else ""
    hosts = {urlsplit(origin).netloc for origin in origins().values()}
    if not url_has_allowed_host_and_scheme(url, allowed_hosts=hosts, require_https=not settings.DEBUG):
        return ""
    parts = urlsplit(url)
    return url if tool_for_origin(f"{parts.scheme}://{parts.netloc}") else ""


def _with_next(name, target):
    return reverse(name) + (f"?{urlencode({'next': target})}" if target else "")


def _render(request, template, title, status=200, **context):
    return render(request, template, {"page_title": seo.page_title(title), "noindex": True, **context}, status=status)


@never_cache
@csrf_protect
@sensitive_post_parameters()
@sensitive_variables("form", "password")
@require_http_methods(["GET", "HEAD", "POST"])
def sign_in(request):
    target = safe_next(request)
    student = sessions.student_of(request.user)
    if student and request.method != "POST":
        return redirect(_with_next("students:password", target) if student.must_change_password
                        else target or reverse("students:account"))
    status = 200
    form = LoginForm(request.POST or None)
    if request.method == "POST":
        status = 400
        if form.is_valid():
            login = form.cleaned_data["login"]
            attempt, wait = throttle.begin(request, login)
            if attempt is None:
                status = 429
                when = f"{wait} s" if wait < 60 else f"{-(-wait // 60)} min"
                form.add_error(None, f"Za dużo nieudanych prób na tym koncie. Spróbuj ponownie za {when}.")
            else:
                user = authenticate(request, username=login, password=form.cleaned_data["password"])
                student = sessions.student_of(user) if user else None
                if student:
                    throttle.succeeded(attempt)
                    sessions.start(request, user)
                    if student.must_change_password:
                        return redirect(_with_next("students:password", target))
                    return redirect(target or reverse("students:account"))
                form.add_error(None, "Login lub hasło są niepoprawne. Jeśli nie pamiętasz hasła, poproś nauczyciela o nowe.")
    return _render(request, "students/login.html", "Logowanie ucznia", status, form=form, next=target)


@never_cache
@csrf_protect
@sensitive_post_parameters()
@sensitive_variables("form")
@require_http_methods(["GET", "HEAD", "POST"])
def change_password(request):
    target = safe_next(request)
    student = sessions.student_of(request.user)
    if not student:
        return redirect(_with_next("students:login", target))
    first = student.must_change_password
    form = PasswordForm(student.user, request.POST or None, first=first)
    if request.method == "POST" and form.is_valid():
        student.user.set_password(form.cleaned_data["new"])
        student.user.save(update_fields=["password"])
        student.must_change_password = False
        student.save(update_fields=["must_change_password"])
        update_session_auth_hash(request, student.user)  # ta sesja zostaje, pozostałe tracą ważność
        return redirect(target or _with_next("students:account", "") + "?haslo=1")
    return _render(request, "students/password.html", "Zmiana hasła", 400 if form.errors else 200,
                   form=form, next=target, first=first)


@never_cache
@require_safe
def account(request):
    student = sessions.student_of(request.user)
    if not student:
        return redirect("students:login")
    if student.must_change_password:
        return redirect("students:password")
    return _render(request, "students/account.html", "Konto ucznia", login=student.user.username,
                   password_changed="haslo" in request.GET,
                   tools=[(tool_name(slug), origin) for slug, origin in origins().items()])


@never_cache
@csrf_protect
@require_POST
def sign_out(request):
    logout(request)
    return redirect("students:signed_out")


@never_cache
@require_safe
def signed_out(request):
    """Każde podłączone narzędzie czyści tu swoją pamięć przeglądarki (ukryte ramki, ta sama witryna)."""
    target = safe_next(request)
    parts = urlsplit(target)
    slug = tool_for_origin(f"{parts.scheme}://{parts.netloc}") if parts.netloc else None
    return _render(request, "students/signed_out.html", "Wylogowano",
                   still_signed_in=sessions.student_of(request.user) is not None,
                   next=target, next_name=tool_name(slug) if slug else "", tools=list(origins().values()))


@require_safe
def data_notice(request):
    return _render(request, "students/data_notice.html", "Informacja o danych ucznia")
