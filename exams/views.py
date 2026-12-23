import logging

from django.conf import settings
from django.contrib import messages
from django.core.cache import cache
from django.db import IntegrityError, transaction
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .models import Exam, Submission

logger = logging.getLogger(__name__)

PASSWORD_FAIL_LIMIT = 40          # błędnych haseł z jednego IP na sprawdzian (cała klasa ma zwykle jedno IP szkoły)
PASSWORD_FAIL_WINDOW = 10 * 60    # sekund


def client_ip(request):
    # gunicorn słucha tylko na 127.0.0.1, przed nim jest nginx hosta, który ustawia X-Real-IP
    return request.META.get("HTTP_X_REAL_IP") or request.META.get("REMOTE_ADDR")


def access_key(exam):
    return f"exam_access_{exam.pk}"


def mine_key(exam):
    return f"exam_mine_{exam.pk}"


def has_access(request, exam):
    return request.session.get(access_key(exam)) == exam.access_token


def get_visible_exam(slug):
    return get_object_or_404(Exam, slug=slug, is_active=True)


@never_cache
def exam_list(request):
    exams = Exam.objects.filter(is_active=True).only("title", "slug", "created_at", "submissions_open")
    return render(request, "exams/exam_list.html", {
        "exams": exams, "noindex": True, "page_title": "Sprawdziany | Szybkie Kursiki",
    })


@never_cache
def exam_detail(request, slug):
    exam = get_visible_exam(slug)

    if request.method == "POST" and "password" in request.POST:
        fail_key = f"exam_pw_fail:{exam.pk}:{client_ip(request)}"
        fails = cache.get(fail_key, 0)
        if fails >= PASSWORD_FAIL_LIMIT:
            messages.error(request, "Za dużo błędnych prób. Odczekaj kilka minut.")
        elif exam.check_password(request.POST.get("password", "")):
            request.session.cycle_key()
            request.session[access_key(exam)] = exam.access_token
            return redirect(exam.get_absolute_url())
        else:
            cache.set(fail_key, fails + 1, PASSWORD_FAIL_WINDOW)
            messages.error(request, "Nieprawidłowe hasło.")
        return redirect(exam.get_absolute_url())

    if not has_access(request, exam):
        return render(request, "exams/exam_password.html", {
            "exam": exam, "noindex": True, "page_title": f"{exam.title} | Sprawdziany",
        })

    taken = dict(exam.submissions.values_list("slot", "uploaded_at"))
    mine = {int(s) for s in request.session.get(mine_key(exam), {})}
    slots = [
        {"number": n, "taken": n in taken, "uploaded_at": taken.get(n), "mine": n in mine}
        for n in exam.slots
    ]
    return render(request, "exams/exam_detail.html", {
        "exam": exam,
        "noindex": True,
        "page_title": f"{exam.title} | Sprawdziany",
        "slots": slots,
        "taken_count": len(taken),
        "max_pdf_mb": settings.EXAM_PDF_MAX_SIZE // (1024 * 1024),
    })


@never_cache
def exam_download(request, slug):
    exam = get_visible_exam(slug)
    if not has_access(request, exam):
        return redirect(exam.get_absolute_url())
    if not exam.zip_file:
        raise Http404("Brak pliku")
    try:
        handle = exam.zip_file.open("rb")
    except FileNotFoundError:
        logger.error("Brak pliku ZIP sprawdzianu %s: %s", exam.pk, exam.zip_file.name)
        raise Http404("Brak pliku")
    return FileResponse(handle, as_attachment=True, filename=exam.zip_original_name or f"{exam.slug}.zip")


def validate_pdf(upload):
    if upload is None:
        return "Wybierz plik PDF."
    if not upload.name.lower().endswith(".pdf"):
        return "Raport musi być plikiem PDF (.pdf)."
    if upload.size > settings.EXAM_PDF_MAX_SIZE:
        return f"Plik jest za duży (maks. {settings.EXAM_PDF_MAX_SIZE // (1024 * 1024)} MB)."
    if upload.size == 0:
        return "Plik jest pusty."
    head = upload.read(1024)
    upload.seek(0)
    if b"%PDF-" not in head:
        return "To nie jest prawidłowy plik PDF. Wyeksportuj raport do PDF i spróbuj ponownie."
    return None


@require_POST
def exam_submit(request, slug):
    exam = get_visible_exam(slug)
    if not has_access(request, exam):
        return redirect(exam.get_absolute_url())
    if not exam.submissions_open:
        messages.error(request, "Oddawanie prac jest zamknięte.")
        return redirect(exam.get_absolute_url())

    try:
        slot = int(request.POST.get("slot", ""))
    except ValueError:
        slot = 0
    if slot not in exam.slots:
        messages.error(request, "Wybierz swój numer z dziennika.")
        return redirect(exam.get_absolute_url())

    upload = request.FILES.get("report")
    error = validate_pdf(upload)
    if error:
        messages.error(request, error)
        return redirect(exam.get_absolute_url())

    mine = request.session.get(mine_key(exam), {})
    ip = client_ip(request)
    existing = Submission.objects.filter(exam=exam, slot=slot).first()

    if existing:
        # podmienić pracę może tylko przeglądarka, która ją oddała
        if mine.get(str(slot)) != existing.pk:
            messages.error(
                request,
                f"Slot nr {slot} jest już zajęty. Sprawdź swój numer z dziennika. "
                "Jeśli to Twój numer, zgłoś się do nauczyciela.",
            )
            return redirect(exam.get_absolute_url())
        old_name = existing.file.name
        existing.original_name = upload.name[:255]
        existing.size = upload.size
        existing.ip_address = ip
        existing.file.save(upload.name, upload, save=False)
        existing.save()
        existing.file.storage.delete(old_name)
        messages.success(request, f"Podmieniono raport w slocie nr {slot}.")
        return redirect(exam.get_absolute_url())

    submission = Submission(
        exam=exam, slot=slot, file=upload, original_name=upload.name[:255], size=upload.size, ip_address=ip,
    )
    try:
        with transaction.atomic():
            submission.save()
    except IntegrityError:
        # ktoś zajął ten slot w tej samej chwili
        if submission.file.name:
            submission.file.storage.delete(submission.file.name)
        messages.error(request, f"Slot nr {slot} został właśnie zajęty. Sprawdź swój numer z dziennika.")
        return redirect(exam.get_absolute_url())

    mine[str(slot)] = submission.pk
    request.session[mine_key(exam)] = mine
    messages.success(request, f"Raport został oddany do slotu nr {slot}.")
    return redirect(exam.get_absolute_url())
