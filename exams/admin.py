import csv
import io
import tempfile
import zipfile

from django import forms
from django.contrib import admin, messages
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.template.defaultfilters import filesizeformat
from django.urls import path, reverse
from django.utils import timezone
from django.utils.html import format_html

from .models import Exam, Submission


class ExamAdminForm(forms.ModelForm):
    new_password = forms.CharField(
        label="Hasło", required=False, strip=True,
        widget=forms.TextInput(attrs={"autocomplete": "off", "placeholder": "nowe hasło"}),
        help_text="Uczniowie podają je, żeby pobrać sprawdzian i oddać pracę. "
                  "Przy edycji zostaw puste, żeby nie zmieniać. Po zmianie hasła uczniowie muszą podać nowe.",
    )

    class Meta:
        model = Exam
        fields = ["title", "slug", "description", "zip_file", "slot_count", "is_active", "submissions_open"]
        # FileInput zamiast ClearableFileInput: plik prywatny nie ma publicznego URL-a,
        # aktualny plik i link do pobrania pokazuje pole „Aktualny plik ZIP”.
        widgets = {"zip_file": forms.FileInput(attrs={"accept": ".zip"})}

    def clean(self):
        cleaned = super().clean()
        if not self.instance.pk and not cleaned.get("new_password"):
            self.add_error("new_password", "Ustaw hasło sprawdzianu.")
        return cleaned

    def clean_slot_count(self):
        count = self.cleaned_data["slot_count"]
        if self.instance.pk:
            used = self.instance.submissions.filter(slot__gt=count).values_list("slot", flat=True)
            if used:
                raise forms.ValidationError(
                    f"Sloty {', '.join(map(str, used))} mają oddane prace. Wyczyść je przed zmniejszeniem liczby slotów."
                )
        return count


class SubmissionInline(admin.TabularInline):
    model = Submission
    extra = 0
    can_delete = True
    fields = ("slot", "original_name", "size_display", "uploaded_at", "download_link")
    readonly_fields = fields
    ordering = ("slot",)
    verbose_name_plural = "Oddane prace (zaznacz „Usuń”, żeby zwolnić pojedynczy slot)"

    def has_add_permission(self, request, obj=None):
        return False

    @admin.display(description="Rozmiar")
    def size_display(self, obj):
        return filesizeformat(obj.size)

    @admin.display(description="Plik")
    def download_link(self, obj):
        if not obj.pk:
            return "-"
        url = reverse("admin:exams_submission_download", args=[obj.pk])
        return format_html('<a href="{}"><i class="fas fa-file-pdf"></i> pobierz</a>', url)


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    form = ExamAdminForm
    change_form_template = "admin/exams/exam/change_form.html"
    list_display = ("title", "slots_status", "is_active", "submissions_open", "created_at", "quick_actions")
    list_editable = ("is_active", "submissions_open")
    search_fields = ("title", "slug")
    prepopulated_fields = {"slug": ("title",)}
    readonly_fields = ("current_zip", "student_link")
    inlines = [SubmissionInline]
    fieldsets = (
        (None, {"fields": ("title", "slug", "student_link", "description")}),
        ("Aplikacja i hasło", {"fields": ("current_zip", "zip_file", "new_password")}),
        ("Oddawanie prac", {"fields": ("slot_count", "is_active", "submissions_open")}),
    )

    def get_queryset(self, request):
        from django.db.models import Count
        return super().get_queryset(request).annotate(_taken=Count("submissions"))

    @admin.display(description="Oddane prace")
    def slots_status(self, obj):
        taken = getattr(obj, "_taken", None)
        if taken is None:
            taken = obj.submissions.count()
        return f"{taken} / {obj.slot_count}"

    @admin.display(description="Akcje")
    def quick_actions(self, obj):
        return format_html(
            '<a class="btn btn-sm btn-primary" href="{}"><i class="fas fa-download"></i> Prace (ZIP)</a> '
            '<a class="btn btn-sm btn-danger" href="{}"><i class="fas fa-broom"></i> Wyczyść sloty</a>',
            reverse("admin:exams_exam_download_submissions", args=[obj.pk]),
            reverse("admin:exams_exam_clear_slots", args=[obj.pk]),
        )

    @admin.display(description="Aktualny plik ZIP")
    def current_zip(self, obj):
        if not obj.pk or not obj.zip_file:
            return "brak (wybierz plik poniżej)"
        try:
            size = filesizeformat(obj.zip_file.size)
        except OSError:
            return format_html('<span style="color:#dc3545">{} – pliku brak na dysku!</span>', obj.zip_original_name)
        return format_html(
            '<a href="{}"><i class="fas fa-file-archive"></i> {}</a> ({})<br>'
            '<small>Wybierz nowy plik poniżej, żeby go podmienić.</small>',
            reverse("admin:exams_exam_download_zip", args=[obj.pk]), obj.zip_original_name, size,
        )

    @admin.display(description="Adres dla uczniów")
    def student_link(self, obj):
        if not obj.pk:
            return "pojawi się po zapisaniu"
        return format_html('<a href="{0}" target="_blank">{0}</a>', obj.get_absolute_url())

    def get_form(self, request, obj=None, **kwargs):
        form = super().get_form(request, obj, **kwargs)
        form.base_fields["zip_file"].required = obj is None
        return form

    def save_model(self, request, obj, form, change):
        new_password = form.cleaned_data.get("new_password")
        if new_password:
            obj.set_password(new_password)
        old_zip = None
        if "zip_file" in form.changed_data and form.cleaned_data.get("zip_file"):
            if change:
                old_zip = Exam.objects.get(pk=obj.pk).zip_file.name
            obj.zip_original_name = form.cleaned_data["zip_file"].name[:255]
        super().save_model(request, obj, form, change)
        if old_zip and old_zip != obj.zip_file.name:
            obj.zip_file.storage.delete(old_zip)
        if change and new_password:
            messages.info(request, "Hasło zmienione. Uczniowie muszą podać nowe hasło.")

    # --- dodatkowe widoki ---

    def get_urls(self):
        wrap = self.admin_site.admin_view
        return [
            path("<int:pk>/pobierz-prace/", wrap(self.download_submissions_view),
                 name="exams_exam_download_submissions"),
            path("<int:pk>/wyczysc-sloty/", wrap(self.clear_slots_view), name="exams_exam_clear_slots"),
            path("<int:pk>/pobierz-zip/", wrap(self.download_zip_view), name="exams_exam_download_zip"),
        ] + super().get_urls()

    def _get_exam(self, request, pk, perm="view"):
        exam = get_object_or_404(Exam, pk=pk)
        allowed = self.has_change_permission(request, exam) if perm == "change" else self.has_view_permission(request, exam)
        if not allowed:
            raise Http404
        return exam

    def download_zip_view(self, request, pk):
        exam = self._get_exam(request, pk)
        try:
            handle = exam.zip_file.open("rb")
        except (FileNotFoundError, ValueError):
            raise Http404("Brak pliku")
        return FileResponse(handle, as_attachment=True, filename=exam.zip_original_name or f"{exam.slug}.zip")

    def download_submissions_view(self, request, pk):
        exam = self._get_exam(request, pk)
        submissions = list(exam.submissions.order_by("slot"))
        if not submissions:
            messages.warning(request, f"„{exam}”: nie ma jeszcze żadnych oddanych prac.")
            return redirect(request.META.get("HTTP_REFERER") or reverse("admin:exams_exam_changelist"))

        stamp = timezone.localtime().strftime("%Y-%m-%d_%H%M")
        folder = f"{exam.slug}_{stamp}"
        by_slot = {s.slot: s for s in submissions}

        report = io.StringIO()
        writer = csv.writer(report, delimiter=";")
        writer.writerow(["Numer", "Plik w paczce", "Oryginalna nazwa", "Oddano", "Rozmiar (B)"])
        for n in exam.slots:
            s = by_slot.get(n)
            if s:
                writer.writerow([n, s.download_name, s.original_name,
                                 timezone.localtime(s.uploaded_at).strftime("%Y-%m-%d %H:%M:%S"), s.size])
            else:
                writer.writerow([n, "", "BRAK PRACY", "", ""])

        tmp = tempfile.TemporaryFile()
        missing = []
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zf:
            for s in submissions:
                try:
                    with s.file.open("rb") as src, zf.open(f"{folder}/{s.download_name}", "w") as dst:
                        while chunk := src.read(1024 * 1024):
                            dst.write(chunk)
                except FileNotFoundError:
                    missing.append(s.slot)
            # BOM, żeby Excel poprawnie pokazał polskie znaki
            zf.writestr(f"{folder}/lista_prac.csv", "﻿" + report.getvalue())
        if missing:
            messages.error(request, f"Na dysku brakuje plików ze slotów: {', '.join(map(str, missing))}.")
        tmp.seek(0)
        return FileResponse(tmp, as_attachment=True, filename=f"{folder}.zip")

    def clear_slots_view(self, request, pk):
        exam = self._get_exam(request, pk, perm="change")
        if not request.user.has_perm("exams.delete_submission"):
            raise Http404
        changelist = reverse("admin:exams_exam_changelist")
        if request.method == "POST":
            deleted = 0
            for s in exam.submissions.all():  # pojedynczo, żeby sygnał usunął pliki z dysku
                s.delete()
                deleted += 1
            if request.POST.get("reopen"):
                exam.submissions_open = True
                exam.save(update_fields=["submissions_open", "updated_at"])
            messages.success(request, f"„{exam}”: wyczyszczono sloty, usunięto {deleted} prac.")
            return redirect(changelist)
        return render(request, "admin/exams/exam/clear_slots.html", {
            **self.admin_site.each_context(request),
            "opts": self.model._meta,
            "exam": exam,
            "taken": exam.submissions.count(),
            "title": f"Wyczyść sloty: {exam}",
        })


@admin.register(Submission)
class SubmissionAdmin(admin.ModelAdmin):
    list_display = ("exam", "slot", "original_name", "size_display", "uploaded_at", "ip_address", "download_link")
    list_filter = ("exam",)
    list_select_related = ("exam",)
    search_fields = ("original_name", "exam__title")
    ordering = ("exam", "slot")
    readonly_fields = ("exam", "slot", "original_name", "size", "uploaded_at", "ip_address", "download_link")
    exclude = ("file",)

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    @admin.display(description="Rozmiar")
    def size_display(self, obj):
        return filesizeformat(obj.size)

    @admin.display(description="Plik")
    def download_link(self, obj):
        url = reverse("admin:exams_submission_download", args=[obj.pk])
        return format_html('<a href="{}"><i class="fas fa-file-pdf"></i> {}</a>', url, obj.download_name)

    def delete_queryset(self, request, queryset):
        for obj in queryset:  # pojedynczo, żeby sygnał usunął pliki z dysku
            obj.delete()

    def get_urls(self):
        return [
            path("<int:pk>/pobierz/", self.admin_site.admin_view(self.download_view), name="exams_submission_download"),
        ] + super().get_urls()

    def download_view(self, request, pk):
        if not self.has_view_permission(request):
            raise Http404
        submission = get_object_or_404(Submission.objects.select_related("exam"), pk=pk)
        try:
            handle = submission.file.open("rb")
        except FileNotFoundError:
            raise Http404("Brak pliku")
        filename = f"{submission.exam.slug}_{submission.download_name}"
        return FileResponse(handle, as_attachment=False, filename=filename, content_type="application/pdf")
