import csv

from django import forms
from django.contrib import admin, messages
from django.contrib.auth import get_user_model
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count
from django.http import HttpResponse, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html
from django.views.decorators.debug import sensitive_variables

from contact.admin import csv_cell

from .accounts import RosterError, create_students, delete_students, parse_roster, reset_passwords
from .models import ProgressEvent, SchoolClass, Student
from .reports import FilterForm, class_rows, task_rows
from .tools import task_label, tool_name

User = get_user_model()
admin.site.unregister(User)


@admin.register(User)
class StaffUserAdmin(UserAdmin):
    """Konta uczniów obsługuje dział „Klasy” (wymaga 2FA), więc tu ich nie ma."""

    def get_queryset(self, request):
        return super().get_queryset(request).filter(student__isnull=True)


class VerifiedAdmin(admin.ModelAdmin):
    """Dane uczniów widzi tylko osoba z uprawnieniami, zalogowana z kodem 2FA. Dotyczy też eksportu i każdego POST."""

    def has_module_permission(self, request):
        return request.user.is_verified() and super().has_module_permission(request)

    def has_view_permission(self, request, obj=None):
        return request.user.is_verified() and super().has_view_permission(request, obj)

    def has_add_permission(self, request):
        return request.user.is_verified() and super().has_add_permission(request)

    def has_change_permission(self, request, obj=None):
        return request.user.is_verified() and super().has_change_permission(request, obj)

    def has_delete_permission(self, request, obj=None):
        return request.user.is_verified() and super().has_delete_permission(request, obj)

    def page(self, request, template, title, **context):
        response = TemplateResponse(request, f"admin/students/{template}", {
            **self.admin_site.each_context(request), "opts": self.model._meta, "title": title, **context})
        response["Cache-Control"] = "no-store"
        return response


def local(value):
    return timezone.localtime(value).strftime("%Y-%m-%d %H:%M") if value else ""


def csv_response(name, header, rows):
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = f'attachment; filename="{name}_{timezone.localdate():%Y%m%d}.csv"'
    response["Cache-Control"] = "no-store"
    response.write("\ufeff")  # Excel rozpoznaje po tym UTF-8
    writer = csv.writer(response, delimiter=";")
    writer.writerow(header)
    writer.writerows([csv_cell("" if v is None else v) for v in row] for row in rows)
    return response


def students_of(school_class):
    return school_class.students.select_related("user", "school_class").order_by("number", "pk")


def export_students(students):
    """Wszystko, co serwis przechowuje o uczniach (bez hasha hasła)."""
    header = ["Login", "Inicjały", "Numer", "Klasa", "Konto od", "Ostatnia aktywność", "Narzędzie", "Id zadania", "Zadanie",
              "Status", "Wynik", "Maks.", "Kto sprawdził", "Dołączone z przeglądarki", "Czas", "Id zdarzenia", "Wersja"]
    rows = []
    for s in students:
        person = [s.user.username, s.initials, s.number, s.school_class.name, local(s.created_at), local(s.last_activity)]
        events = [[tool_name(e.tool), e.task_id, task_label(e.tool, e.task_id), e.get_status_display(), e.score, e.max_score,
                   e.get_source_display(), "tak" if e.imported else "nie", local(e.created_at), e.event_id, e.schema_version]
                  for e in s.events.order_by("created_at", "pk")]
        rows += [person + e for e in events] or [person + [""] * 11]
    return csv_response("dane_uczniow", header, rows)


class RosterForm(forms.Form):
    lista = forms.CharField(
        label="Lista uczniów", max_length=5000,
        widget=forms.Textarea(attrs={"rows": 14, "class": "form-control", "placeholder": "AG, 12\nBK, 13", "spellcheck": "false"}),
        help_text="Jeden uczeń w wierszu: inicjały, numer w dzienniku. Bez imion i nazwisk.")


class MoveForm(forms.Form):
    cel = forms.CharField(label="Klasa docelowa", max_length=30, strip=True,
                          widget=forms.TextInput(attrs={"class": "form-control", "list": "klasy", "autocomplete": "off"}),
                          help_text="Wybierz istniejącą albo wpisz nową, np. 4tpi.")


@admin.register(SchoolClass)
class SchoolClassAdmin(VerifiedAdmin):
    list_display = ["name", "student_count", "links"]
    fields = ["name"]

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_count=Count("students"))

    @admin.display(description="Uczniowie", ordering="_count")
    def student_count(self, obj):
        return obj._count

    @admin.display(description="")
    def links(self, obj):
        return format_html(
            '<a class="btn btn-sm btn-primary" href="{}">Postępy</a> <a class="btn btn-sm btn-secondary" href="{}">Dodaj uczniów</a>',
            reverse("admin:students_class", args=[obj.pk]), reverse("admin:students_add", args=[obj.pk]))

    def has_delete_permission(self, request, obj=None):
        # Klasę z uczniami usuwa się akcją „Usuń trwale” w widoku klasy, która pokazuje, co zniknie.
        return super().has_delete_permission(request, obj) and (obj is None or not obj.students.exists())

    def get_actions(self, request):
        return {}

    def response_add(self, request, obj, post_url_continue=None):
        return redirect("admin:students_add", obj.pk)

    def get_urls(self):
        wrap = self.admin_site.admin_view
        return [
            path("zadania/", wrap(self.tasks_view), name="students_tasks"),
            path("<int:pk>/postepy/", wrap(self.class_view), name="students_class"),
            path("<int:pk>/dodaj/", wrap(self.add_students_view), name="students_add"),
            path("<int:pk>/akcja/", wrap(self.action_view), name="students_action"),
            *super().get_urls(),
        ]

    def class_view(self, request, pk):
        if not self.has_view_permission(request):
            raise PermissionDenied
        school_class = get_object_or_404(SchoolClass, pk=pk)
        form = FilterForm(request.GET, with_class=False)
        rows = class_rows(list(students_of(school_class)), form)
        if "csv" in request.GET:
            header = ["Numer", "Inicjały", "Login", "Ostatnia aktywność"]
            for tool in form.tools:
                header += [f"{tool_name(tool)}: ukończone", f"{tool_name(tool)}: wszystkie", f"{tool_name(tool)}: podejścia"]
            return csv_response("postepy_klasy", header, (
                [s.number, s.initials, s.user.username, local(s.last_activity)]
                + [v for c in cells for v in (c["done"], c["total"] or "", c["attempts"])] for s, cells in rows))
        return self.page(request, "class.html", f"Klasa {school_class}", school_class=school_class, form=form, rows=rows,
                         tools=[tool_name(t) for t in form.tools], can_change=self.has_change_permission(request),
                         can_delete=self.has_delete_permission(request))

    @sensitive_variables("cards")
    def add_students_view(self, request, pk):
        if not (self.has_change_permission(request) and self.has_add_permission(request)):
            raise PermissionDenied
        school_class = get_object_or_404(SchoolClass, pk=pk)
        form = RosterForm(request.POST or None)
        if request.method == "POST" and form.is_valid():
            try:
                with transaction.atomic():
                    # Blokada klasy: dwukrotne kliknięcie „Utwórz” nie założy podwójnych kont
                    SchoolClass.objects.select_for_update().get(pk=pk)
                    rows = parse_roster(form.cleaned_data["lista"], school_class.students.values_list("number", flat=True))
                    cards = create_students(school_class, rows)
            except RosterError as exc:
                for text in exc.args[0]:
                    form.add_error("lista", text)
            else:
                self.log_change(request, school_class, f"Dodano uczniów: {len(cards)}.")
                return self.cards(request, school_class, cards)
        return self.page(request, "add_students.html", f"Dodaj uczniów do klasy {school_class}",
                         school_class=school_class, form=form)

    def cards(self, request, school_class, cards):
        """Hasła są tylko w tej jednej odpowiedzi: nie trafiają do bazy, sesji ani logów."""
        return self.page(request, "cards.html", f"Karteczki: {school_class}", school_class=school_class, cards=cards)

    @sensitive_variables("cards")
    def action_view(self, request, pk):
        if request.method != "POST":
            return HttpResponseNotAllowed(["POST"])
        action = request.POST.get("akcja")
        allowed = {"eksport": self.has_view_permission, "hasla": self.has_change_permission,
                   "przenies": self.has_change_permission, "usun": self.has_delete_permission}
        if action not in allowed or not allowed[action](request):
            raise PermissionDenied
        school_class = get_object_or_404(SchoolClass, pk=pk)
        back = redirect("admin:students_class", pk)
        students = students_of(school_class)
        ids = [int(i) for i in request.POST.getlist("uczen") if i.isdecimal()]
        students = students.filter(pk__in=ids)
        count = len(students)
        if not count:
            messages.warning(request, "Zaznacz co najmniej jednego ucznia.")
            return back
        if action == "eksport":
            return export_students(students)

        confirmed = request.POST.get("potwierdzam") == "tak"
        form = MoveForm(request.POST if confirmed else None) if action == "przenies" else None
        if confirmed and (form is None or form.is_valid()):
            if action == "hasla":
                cards = reset_passwords(students)
                self.log_change(request, school_class, f"Zresetowano hasła: {count}.")
                return self.cards(request, school_class, cards)
            if action == "przenies":
                with transaction.atomic():
                    target, _ = SchoolClass.objects.get_or_create(name=form.cleaned_data["cel"])
                    Student.objects.filter(pk__in=ids, school_class=school_class).update(school_class=target)
                self.log_change(request, target, f"Przeniesiono uczniów z klasy {school_class}: {count}.")
                messages.success(request, f"Przeniesiono do klasy {target}: {count}. Loginy i wyniki bez zmian.")
                return redirect("admin:students_class", target.pk)
            delete_students(students)
            self.log_change(request, school_class, f"Trwale usunięto uczniów: {count}.")
            messages.success(request, f"Trwale usunięto uczniów razem z wynikami: {count}. "
                                      "Z kopii zapasowych znikną po około 14 dniach.")
            return back
        return self.page(request, "confirm.html", {
            "hasla": "Nowe hasła startowe", "przenies": "Przenieś do innej klasy", "usun": "Usuń trwale"}[action],
            school_class=school_class, students=students, action=action, form=form,
            events=ProgressEvent.objects.filter(student__in=students).count(),
            classes=SchoolClass.objects.exclude(pk=pk))

    def tasks_view(self, request):
        if not self.has_view_permission(request):
            raise PermissionDenied
        form = FilterForm(request.GET)
        rows = task_rows(form)
        if "csv" in request.GET:
            return csv_response("zadania", ["Narzędzie", "Id zadania", "Zadanie", "Próbowało", "Ukończyło", "Ukończenia %",
                                            "Podejścia na ucznia"],
                                ([r[k] for k in ("tool", "task_id", "label", "tried", "done", "percent", "per_student")] for r in rows))
        return self.page(request, "tasks.html", "Najtrudniejsze zadania", form=form, rows=rows)


@admin.register(Student)
class StudentAdmin(VerifiedAdmin):
    list_display = ["login", "initials", "number", "school_class", "last_activity", "history_link"]
    list_filter = ["school_class"]
    list_select_related = ["user", "school_class"]
    fields = ["login", "initials", "number", "school_class", "must_change_password", "last_activity", "created_at", "history_link"]
    readonly_fields = ["login", "must_change_password", "last_activity", "created_at", "history_link"]
    # Bez search_fields: szukany login trafiłby do adresu, a więc do logów nginx.

    @admin.display(description="Login", ordering="user__username")
    def login(self, obj):
        return obj.user.username

    @admin.display(description="Postępy")
    def history_link(self, obj):
        return format_html('<a href="{}">Historia i wyniki</a>', reverse("admin:students_history", args=[obj.pk]))

    def has_add_permission(self, request):
        return False  # konta powstają z listy, w widoku klasy

    def has_delete_permission(self, request, obj=None):
        return False  # usuwanie w widoku klasy kasuje też konto logowania

    def get_urls(self):
        return [path("<int:pk>/historia/", self.admin_site.admin_view(self.history_view), name="students_history"),
                *super().get_urls()]

    def history_view(self, request, pk):
        if not self.has_view_permission(request):
            raise PermissionDenied
        student = get_object_or_404(Student.objects.select_related("user", "school_class"), pk=pk)
        form = FilterForm(request.GET, with_class=False)
        events = form.apply(student.events.all())
        if "csv" in request.GET:
            return csv_response("historia_ucznia", ["Czas", "Narzędzie", "Id zadania", "Zadanie", "Status", "Wynik", "Maks.",
                                                    "Kto sprawdził", "Dołączone z przeglądarki"],
                                ([local(e.created_at), tool_name(e.tool), e.task_id, task_label(e.tool, e.task_id),
                                  e.get_status_display(), e.score, e.max_score, e.get_source_display(),
                                  "tak" if e.imported else "nie"] for e in events))
        [(_, summary)] = class_rows([student], form)
        page = Paginator(events, 100).get_page(request.GET.get("p"))
        for e in page:
            e.tool_name, e.label = tool_name(e.tool), task_label(e.tool, e.task_id)
        query = request.GET.copy()
        query.pop("p", None)
        return self.page(request, "history.html", f"Uczeń {student.user.username}", student=student, form=form,
                         summary=summary, events=page, query=query.urlencode())
