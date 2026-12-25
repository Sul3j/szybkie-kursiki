"""Zestawienia do panelu: wszystkie widoki korzystają z tych samych filtrów."""
from datetime import datetime, time, timedelta

from django import forms
from django.db.models import Count, Q
from django.utils import timezone

from .models import ProgressEvent, SchoolClass
from .tools import NAMES, catalog, origins, task_label, tool_name

DONE = Q(status=ProgressEvent.Status.COMPLETED)
LIVE = Q(imported=False)  # przy wynikach dołączonych z przeglądarki nie znamy liczby podejść


def date_field(label):
    return forms.DateField(label=label, required=False, widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))


class FilterForm(forms.Form):
    klasa = forms.ModelChoiceField(SchoolClass.objects.all(), label="Klasa", required=False, empty_label="Wszystkie klasy")
    narzedzie = forms.ChoiceField(label="Narzędzie", required=False, choices=[("", "Wszystkie narzędzia"), *NAMES.items()])
    od = date_field("Od")
    do = date_field("Do")

    def __init__(self, *args, with_class=True, **kwargs):
        super().__init__(*args, **kwargs)
        if not with_class:
            del self.fields["klasa"]
        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

    def apply(self, events):
        data = self.cleaned_data if self.is_valid() else {}
        midnight = lambda day: timezone.make_aware(datetime.combine(day, time.min))  # noqa: E731
        if data.get("klasa"):
            events = events.filter(student__school_class=data["klasa"])
        if data.get("narzedzie"):
            events = events.filter(tool=data["narzedzie"])
        if data.get("od"):
            events = events.filter(created_at__gte=midnight(data["od"]))
        if data.get("do"):
            events = events.filter(created_at__lt=midnight(data["do"] + timedelta(days=1)))
        return events

    @property
    def tools(self):
        """Wybrane narzędzie albo wszystkie podłączone."""
        chosen = self.is_valid() and self.cleaned_data.get("narzedzie")
        return [chosen] if chosen else list(origins())


def percent(part, whole):
    return round(100 * part / whole) if whole else None


def class_rows(students, form):
    """[(uczeń, [{narzędzie, ukończone, wszystkie, procent, podejścia}])]"""
    counts = {(r["student"], r["tool"]): r for r in form.apply(ProgressEvent.objects.filter(student__in=students))
              .order_by().values("student", "tool")
              .annotate(done=Count("task_id", filter=DONE, distinct=True), attempts=Count("pk"))}
    result = []
    for student in students:
        cells = []
        for tool in form.tools:
            row = counts.get((student.pk, tool), {"done": 0, "attempts": 0})
            total = len(catalog(tool))
            cells.append({"tool": tool, "name": tool_name(tool), "done": row["done"], "attempts": row["attempts"],
                          "total": total, "percent": percent(row["done"], total)})
        result.append((student, cells))
    return result


def task_rows(form):
    """Zadania od najtrudniejszych: najniższy odsetek uczniów, którzy ukończyli, potem najwięcej podejść."""
    rows = []
    for r in form.apply(ProgressEvent.objects.all()).order_by().values("tool", "task_id").annotate(
            tried=Count("student", distinct=True), done=Count("student", filter=DONE, distinct=True),
            events=Count("pk", filter=LIVE), active=Count("student", filter=LIVE, distinct=True)):
        rows.append({"tool": tool_name(r["tool"]), "task_id": r["task_id"], "label": task_label(r["tool"], r["task_id"]),
                     "tried": r["tried"], "done": r["done"], "percent": percent(r["done"], r["tried"]),
                     "per_student": round(r["events"] / r["active"], 1) if r["active"] else None})
    return sorted(rows, key=lambda r: (r["percent"], -(r["per_student"] or 0), r["tool"], r["task_id"]))
