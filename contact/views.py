from django.conf import settings
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters, sensitive_variables
from django.views.decorators.http import require_http_methods, require_safe

from main_app import seo
from main_app.views import crumbs

from .forms import ContactForm
from .models import ContactMessage
from .notifications import notify
from .pages import lesson_page
from .ratelimit import allow


@never_cache
@csrf_protect
@sensitive_post_parameters()
@sensitive_variables("form", "message")
@require_http_methods(["GET", "HEAD", "POST"])
def contact(request):
    page_path, page_title = lesson_page((request.POST if request.method == "POST" else request.GET).get("strona"))
    status = 200
    if request.method == "POST":
        form = ContactForm(request.POST)
        if form.is_spam:
            # Bez udawanego „wysłano”: gdyby pole wypełniło autouzupełnianie, człowiek wyśle jeszcze raz.
            data = request.POST.copy()
            data["dodatkowe"] = ""
            form = ContactForm(data)
            form.add_error(None, "Wiadomość nie została wysłana. Sprawdź ją i wyślij jeszcze raz.")
            status = 400
        elif not form.is_valid():
            status = 400
        elif not allow(request):
            form.add_error(None, "Z tego łącza wysłano już dużo wiadomości. Spróbuj ponownie za godzinę "
                                 "albo napisz na kontakt@szybkie-kursiki.pl.")
            status = 429
        else:
            message = form.save(commit=False)
            message.page_path = page_path
            message.save()
            notify(message)
            return redirect("contact:sent")
    else:
        form = ContactForm(initial={"topic": ContactMessage.Topic.ERROR if page_path else ""})
    return render(request, "contact/contact.html", {
        "form": form,
        "lesson_path": page_path,
        "lesson_title": page_title,
        "retention_months": settings.CONTACT_RETENTION_MONTHS,
        "page_title": seo.page_title("Kontakt"),
        "page_description": "Zgłoś błąd w lekcji, zadaj pytanie albo zaproponuj zmianę w serwisie Szybkie Kursiki.",
        "crumbs": crumbs(("Kontakt", reverse("contact:form"))),
    }, status=status)


@require_safe
def sent(request):
    return render(request, "contact/sent.html", {"page_title": seo.page_title("Wiadomość wysłana"), "noindex": True})


@require_safe
def terms(request):
    return render(request, "contact/terms.html", {
        "provider_address": settings.CONTACT_PROVIDER_ADDRESS,
        "retention_months": settings.CONTACT_RETENTION_MONTHS,
        "page_title": seo.page_title("Regulamin formularza kontaktowego"),
        "page_description": "Zasady korzystania z formularza kontaktowego serwisu szybkie-kursiki.pl.",
        "crumbs": crumbs(("Kontakt", reverse("contact:form")), ("Regulamin", reverse("contact:terms"))),
    })
