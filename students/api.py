"""API postępów dla narzędzi na subdomenach.

Subdomeny są „same-site”, więc SameSite=Lax nie chroni przed żądaniami z nich. Dlatego każdy zapis wymaga
nagłówka Origin z listy podłączonych narzędzi i treści application/json (wymusza zapytanie wstępne CORS).
Narzędzie wynika z Origin: jedno narzędzie nie zapisze ani nie odczyta postępów innego.
"""
import json
import math
import re
import uuid
from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.contrib.auth import logout
from django.db.models import Count, Max, Q
from django.http import HttpResponse, JsonResponse
from django.utils import timezone
from django.utils.cache import patch_vary_headers
from django.views.decorators.csrf import csrf_exempt

from .models import ProgressEvent
from .sessions import current_student
from .tools import tool_for_origin

SCHEMA_VERSION = 1
MAX_BATCH = 100
MAX_BODY = 64 * 1024
TASK_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}")
Status, Source = ProgressEvent.Status, ProgressEvent.Source


def error(status, code):
    return JsonResponse({"error": code}, status=status)


def endpoint(method):
    def decorate(view):
        @csrf_exempt
        @wraps(view)
        def wrapper(request):
            origin = request.headers.get("Origin")
            tool = tool_for_origin(origin) if origin else None
            if request.method == "OPTIONS":
                response = HttpResponse(status=204 if tool else 403)
                if tool:
                    response["Access-Control-Allow-Methods"] = method
                    response["Access-Control-Allow-Headers"] = "Content-Type"
                    response["Access-Control-Max-Age"] = "600"
            elif request.method != method:
                response = error(405, "method")
            elif not tool:
                response = error(403, "origin")
            elif method == "POST" and request.content_type != "application/json":
                response = error(415, "content-type")
            elif not settings.STUDENT_ACCOUNTS_ENABLED:
                # „me” bez pola „student” = narzędzie działa bez konta i chowa przycisk (bez błędu w konsoli).
                # Pozostałe: 503, więc wyniki z otwartej karty czekają w przeglądarce i nie giną.
                response = JsonResponse({"accounts": False}) if view.__name__ == "me" else error(503, "disabled")
            else:
                response = view(request, tool)
            if tool:
                response["Access-Control-Allow-Origin"] = origin
                response["Access-Control-Allow-Credentials"] = "true"
            response["Cache-Control"] = "no-store"
            patch_vary_headers(response, ["Origin"])
            return response
        return wrapper
    return decorate


@endpoint("GET")
def me(request, tool):
    student = current_student(request)
    return JsonResponse({"student": {"login": student.user.username} if student else None})


@endpoint("GET")
def progress(request, tool):
    student = current_student(request)
    if not student:
        return error(401, "login")
    rows = ProgressEvent.objects.filter(student=student, tool=tool).order_by().values("task_id").annotate(
        done=Count("pk", filter=Q(status=Status.COMPLETED)), attempts=Count("pk"), best=Max("score"), max=Max("max_score"))
    return JsonResponse({"login": student.user.username, "tasks": {r["task_id"]: {
        "status": Status.COMPLETED if r["done"] else Status.ATTEMPTED,
        "attempts": r["attempts"], "score": r["best"], "maxScore": r["max"]} for r in rows}})


@endpoint("POST")
def end_session(request, tool):
    logout(request)
    return JsonResponse({"student": None})


def _number(value):
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 100_000:
        raise ValueError("score")
    return float(value)


def parse_event(data, tool):
    """Słownik pól modelu albo ValueError z nazwą błędnego pola."""
    if not isinstance(data, dict):
        raise ValueError("event")
    try:
        event_id = uuid.UUID(data["id"])
    except (KeyError, ValueError, TypeError, AttributeError):
        raise ValueError("id") from None
    if data.get("tool") != tool:
        raise ValueError("tool")
    task = data.get("task")
    if not isinstance(task, str) or not TASK_ID.fullmatch(task):
        raise ValueError("task")
    if data.get("status") not in Status.values:
        raise ValueError("status")
    version = data.get("v")
    if type(version) is not int or version != SCHEMA_VERSION:
        raise ValueError("v")
    score, max_score = _number(data.get("score")), _number(data.get("maxScore"))
    if (score is None) != (max_score is None) or (score is not None and score > max_score):
        raise ValueError("score")
    return {
        "event_id": event_id, "tool": tool, "task_id": task, "status": data["status"], "schema_version": version,
        "score": score, "max_score": max_score, "imported": data.get("imported") is True,
        # Przeglądarka nie może podać się za serwer: rozróżniamy tylko sprawdzone i odhaczone.
        "source": Source.SELF if data.get("check") == "self" else Source.BROWSER,
    }


@endpoint("POST")
def events(request, tool):
    student = current_student(request)
    if not student:
        return error(401, "login")
    if int(request.META.get("CONTENT_LENGTH") or 0) > MAX_BODY:
        return error(413, "size")
    try:
        data = json.loads(request.body)
        items = data["events"]
        account = data["account"]
    except (ValueError, KeyError, TypeError, RecursionError):
        return error(400, "format")
    if not isinstance(items, list) or not 0 < len(items) <= MAX_BATCH:
        return error(400, "format")
    # Konto ustala sesja. Pole „account” to tylko bezpiecznik: kolejka jednego ucznia nie zapisze się drugiemu.
    if account != student.user.username:
        return error(409, "account")
    recent = ProgressEvent.objects.filter(student=student, created_at__gt=timezone.now() - timedelta(days=1)).count()
    if recent + len(items) > settings.STUDENT_EVENTS_PER_DAY:
        return error(429, "limit")

    rows, rejected = [], []
    for item in items:
        try:
            rows.append(ProgressEvent(student=student, **parse_event(item, tool)))
        except ValueError as exc:
            rejected.append({"id": item.get("id") if isinstance(item, dict) else None, "error": str(exc)})
    # Powtórzone id zdarzenia pomija ograniczenie UNIQUE w bazie, także przy równoległych żądaniach.
    ProgressEvent.objects.bulk_create(rows, ignore_conflicts=True)
    return JsonResponse({"accepted": [str(r.event_id) for r in rows], "rejected": rejected})
