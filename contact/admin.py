import csv

from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import HttpResponse, HttpResponseNotAllowed
from django.shortcuts import redirect
from django.template.response import TemplateResponse
from django.urls import path
from django.utils import timezone
from django.utils.text import Truncator

from .dates import retention_cutoff
from .models import ContactMessage

Status = ContactMessage.Status


def stale_messages():
    return ContactMessage.objects.exclude(status=Status.CLOSED).filter(created_at__lte=retention_cutoff())


def csv_cell(value):
    """Apostrof przed znakiem, od którego arkusz zacząłby formułę (także po spacjach)."""
    text = str(value)
    if text.lstrip()[:1] in ("=", "+", "-", "@", "＝", "＋", "－", "＠") or text[:1] in ("\t", "\r", "\n"):
        return "'" + text
    return text


class StaleFilter(admin.SimpleListFilter):
    title = "Zaległe"
    parameter_name = "zalegle"

    def lookups(self, request, model_admin):
        return [("1", f"Otwarte ponad {settings.CONTACT_RETENTION_MONTHS} mies.")]

    def queryset(self, request, queryset):
        return queryset.filter(pk__in=stale_messages().values("pk")) if self.value() == "1" else queryset


class SearchForm(forms.Form):
    q = forms.CharField(label="Szukany tekst lub adres e-mail", max_length=254)


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ["created_at", "topic", "preview", "status"]
    list_display_links = ["created_at", "preview"]
    list_filter = ["status", "topic", StaleFilter, "created_at"]
    list_per_page = 50
    readonly_fields = ["created_at", "topic", "body", "email", "page_path", "closed_at", "notified_at"]
    fields = ["created_at", "topic", "page_path", "body", "email", "status", "closed_at", "note", "notified_at"]
    # Bez search_fields: wyszukiwarka Django wpisuje szukany tekst do adresu (?q=), a adresy są w logach nginx.
    # Szukanie i eksport idą przez POST (search_view).

    @admin.display(description="Początek treści")
    def preview(self, obj):
        return Truncator(" ".join(obj.body.split())).chars(80)

    def has_add_permission(self, request):
        return False

    def get_urls(self):
        wrap = self.admin_site.admin_view
        return [
            path("szukaj/", wrap(self.search_view), name="contact_search"),
            path("eksport/", wrap(self.export_view), name="contact_export"),
            path("usun-adres/", wrap(self.delete_address_view), name="contact_delete_address"),
            *super().get_urls(),
        ]

    def _context(self, request, title, **extra):
        return {**self.admin_site.each_context(request), "opts": self.model._meta, "title": title, **extra}

    def search_view(self, request):
        if not self.has_view_permission(request):
            raise PermissionDenied
        form = SearchForm(request.POST or None)
        results, address = None, ""
        if form.is_valid():
            q = form.cleaned_data["q"]
            results = ContactMessage.objects.filter(
                Q(email__icontains=q) | Q(body__icontains=q) | Q(note__icontains=q) | Q(page_path__icontains=q))
            address = q if ContactMessage.objects.filter(email__iexact=q).exists() else ""
        return TemplateResponse(request, "admin/contact/contactmessage/search.html", self._context(
            request, "Szukaj wiadomości", form=form, results=results, address=address,
            can_delete=self.has_delete_permission(request),
        ))

    def _by_address(self, request):
        email = request.POST.get("email", "").strip()
        return email, ContactMessage.objects.filter(email__iexact=email) if email else ContactMessage.objects.none()

    def export_view(self, request):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        if not self.has_view_permission(request):
            raise PermissionDenied
        _, found = self._by_address(request)
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = f'attachment; filename="wiadomosci_{timezone.localdate():%Y%m%d}.csv"'
        response.write("\ufeff")  # Excel rozpoznaje po tym UTF-8
        writer = csv.writer(response, delimiter=";")
        writer.writerow(["Numer", "Data", "Temat", "E-mail", "Strona", "Treść", "Status", "Data zamknięcia", "Notatka"])

        def local(value):
            return timezone.localtime(value).strftime("%Y-%m-%d %H:%M") if value else ""

        for m in found.order_by("created_at"):
            writer.writerow([csv_cell(v) for v in (
                m.pk, local(m.created_at), m.get_topic_display(), m.email, m.page_path, m.body,
                m.get_status_display(), local(m.closed_at), m.note)])
        return response

    def delete_address_view(self, request):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        if not self.has_delete_permission(request):
            raise PermissionDenied
        email, found = self._by_address(request)
        if request.POST.get("potwierdzam") == "tak" and found.exists():
            self.log_deletions(request, found)
            count = found.count()
            found.delete()
            self.message_user(request, f"Trwale usunięto wiadomości: {count}.", messages.SUCCESS)
            return redirect("admin:contact_contactmessage_changelist")
        return TemplateResponse(request, "admin/contact/contactmessage/delete_address.html", self._context(
            request, "Usuń wiadomości z adresu", email=email, results=found))
