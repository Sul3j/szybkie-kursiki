"""Sesja ucznia: do zamknięcia przeglądarki i najwyżej 2 godziny bezczynności (liczone na serwerze)."""
import time

from django.conf import settings
from django.contrib.auth import login, logout
from django.http import Http404
from django.utils import timezone

from .models import Student

SEEN = "student_seen"
TOUCH_EVERY = 60  # s; nie zapisujemy sesji przy każdym żądaniu


def start(request, user):
    login(request, user)
    request.session.set_expiry(0)
    _touch(request)


def _touch(request):
    request.session[SEEN] = int(time.time())
    Student.objects.filter(user=request.user).update(last_activity=timezone.now())


def current_student(request):
    """Uczeń z sesji albo None. Konto z hasłem startowym nie ma dostępu do niczego poza zmianą hasła."""
    student = student_of(request.user)
    return student if student and not student.must_change_password else None


def student_of(user):
    if not user.is_authenticated or user.is_staff:
        return None
    return Student.objects.select_related("user").filter(user=user).first()


class StudentSessionMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Bez ciasteczka nie ruszamy sesji: strony dla gości działają i buforują się jak dotąd.
        if settings.SESSION_COOKIE_NAME in request.COOKIES:
            seen = request.session.get(SEEN)
            if seen is not None:
                idle = time.time() - seen
                if idle > settings.STUDENT_IDLE_SECONDS:
                    logout(request)
                elif idle > TOUCH_EVERY and request.user.is_authenticated:
                    _touch(request)
        return self.get_response(request)

    def process_view(self, request, view, args, kwargs):
        if not settings.STUDENT_ACCOUNTS_ENABLED and request.resolver_match.app_name == "students":
            raise Http404
