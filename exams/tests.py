import io
import os
import shutil
import tempfile
import zipfile

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Exam, Submission

TEST_STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"


def pdf_upload(name="raport.pdf", content=PDF):
    return SimpleUploadedFile(name, content, content_type="application/pdf")


class ExamTestBase(TestCase):
    def setUp(self):
        self.private_root = tempfile.mkdtemp()
        self.media_root = tempfile.mkdtemp()
        self.override = override_settings(
            PRIVATE_MEDIA_ROOT=self.private_root, MEDIA_ROOT=self.media_root, SECURE_SSL_REDIRECT=False,
            STORAGES=TEST_STORAGES,
        )
        self.override.enable()
        cache.clear()
        self.exam = Exam(title="Sprawdzian C#", slug="sprawdzian-cs", slot_count=16)
        self.exam.set_password("tajne123")
        self.exam.zip_file.save("Aplikacja.zip", SimpleUploadedFile("Aplikacja.zip", b"PK\x05\x06" + b"\0" * 18), save=False)
        self.exam.zip_original_name = "Aplikacja.zip"
        self.exam.save()
        self.detail_url = reverse("exams:detail", args=[self.exam.slug])
        self.submit_url = reverse("exams:submit", args=[self.exam.slug])
        self.download_url = reverse("exams:download", args=[self.exam.slug])

    def tearDown(self):
        self.override.disable()
        shutil.rmtree(self.private_root, ignore_errors=True)
        shutil.rmtree(self.media_root, ignore_errors=True)

    def login_student(self, client=None, password="tajne123"):
        client = client or self.client
        return client.post(self.detail_url, {"password": password})

    def submit(self, slot, upload=None, client=None):
        client = client or self.client
        return client.post(self.submit_url, {"slot": slot, "report": upload or pdf_upload()}, follow=True)


class StudentAccessTests(ExamTestBase):
    def test_list_shows_only_active(self):
        Exam.objects.create(title="Ukryty", slug="ukryty", is_active=False, password_hash="x", zip_file="x.zip")
        response = self.client.get(reverse("exams:list"))
        self.assertContains(response, "Sprawdzian C#")
        self.assertNotContains(response, "Ukryty")

    def test_inactive_exam_is_404(self):
        self.exam.is_active = False
        self.exam.save()
        self.assertEqual(self.client.get(self.detail_url).status_code, 404)

    def test_password_required(self):
        response = self.client.get(self.detail_url)
        self.assertTemplateUsed(response, "exams/exam_password.html")
        self.assertNotContains(response, "Pobierz aplikację")
        self.assertRedirects(self.client.get(self.download_url), self.detail_url)

    def test_wrong_password(self):
        response = self.client.post(self.detail_url, {"password": "zle"}, follow=True)
        self.assertContains(response, "Nieprawidłowe hasło")
        self.assertTemplateUsed(response, "exams/exam_password.html")

    def test_correct_password_unlocks_download(self):
        self.login_student()
        response = self.client.get(self.detail_url)
        self.assertTemplateUsed(response, "exams/exam_detail.html")
        response = self.client.get(self.download_url)
        self.assertEqual(response.status_code, 200)
        self.assertIn('attachment; filename="Aplikacja.zip"', response["Content-Disposition"])
        self.assertTrue(b"".join(response.streaming_content).startswith(b"PK"))

    def test_password_change_revokes_access(self):
        self.login_student()
        self.exam.set_password("nowe")
        self.exam.save()
        self.assertTemplateUsed(self.client.get(self.detail_url), "exams/exam_password.html")

    def test_rate_limit(self):
        from . import views
        for _ in range(views.PASSWORD_FAIL_LIMIT):
            self.client.post(self.detail_url, {"password": "zle"})
        response = self.client.post(self.detail_url, {"password": "tajne123"}, follow=True)
        self.assertContains(response, "Za dużo błędnych prób")

    def test_files_are_outside_media_root(self):
        path = self.exam.zip_file.path
        self.assertTrue(path.startswith(self.private_root))
        with self.assertRaises(ValueError):
            self.exam.zip_file.url


class SubmissionTests(ExamTestBase):
    def setUp(self):
        super().setUp()
        self.login_student()

    def test_submit_pdf(self):
        response = self.submit(5)
        self.assertContains(response, "Raport został oddany do slotu nr 5")
        sub = Submission.objects.get(exam=self.exam, slot=5)
        self.assertEqual(sub.original_name, "raport.pdf")
        self.assertTrue(os.path.exists(sub.file.path))
        self.assertTrue(sub.file.path.startswith(self.private_root))

    def test_requires_access(self):
        other = self.client_class()
        response = other.post(self.submit_url, {"slot": 1, "report": pdf_upload()})
        self.assertRedirects(response, self.detail_url)
        self.assertFalse(Submission.objects.exists())

    def test_rejects_non_pdf(self):
        response = self.submit(1, SimpleUploadedFile("raport.pdf", b"to nie jest pdf"))
        self.assertContains(response, "To nie jest prawidłowy plik PDF")
        response = self.submit(1, SimpleUploadedFile("raport.docx", PDF))
        self.assertContains(response, "musi być plikiem PDF")
        self.assertFalse(Submission.objects.exists())

    @override_settings(EXAM_PDF_MAX_SIZE=10)
    def test_rejects_too_big(self):
        response = self.submit(1)
        self.assertContains(response, "za duży")

    def test_rejects_slot_out_of_range(self):
        for slot in (0, 17, "abc"):
            self.assertContains(self.submit(slot), "Wybierz swój numer")
        self.assertFalse(Submission.objects.exists())

    def test_other_student_cannot_overwrite(self):
        self.submit(3)
        other = self.client_class()
        self.login_student(other)
        response = self.submit(3, pdf_upload("cudzy.pdf"), client=other)
        self.assertContains(response, "Slot nr 3 jest już zajęty")
        self.assertEqual(Submission.objects.get(slot=3).original_name, "raport.pdf")

    def test_same_browser_can_replace(self):
        self.submit(3)
        old_path = Submission.objects.get(slot=3).file.path
        response = self.submit(3, pdf_upload("poprawiony.pdf"))
        self.assertContains(response, "Podmieniono raport")
        sub = Submission.objects.get(slot=3)
        self.assertEqual(sub.original_name, "poprawiony.pdf")
        self.assertFalse(os.path.exists(old_path))
        self.assertEqual(Submission.objects.count(), 1)

    def test_closed_submissions(self):
        self.exam.submissions_open = False
        self.exam.save()
        response = self.submit(1)
        self.assertContains(response, "Oddawanie prac jest zamknięte")
        self.assertFalse(Submission.objects.exists())

    def test_slot_grid_marks_taken(self):
        self.submit(2)
        response = self.client.get(self.detail_url)
        self.assertEqual(len(response.context["slots"]), 16)
        slot2 = response.context["slots"][1]
        self.assertTrue(slot2["taken"] and slot2["mine"])
        self.assertContains(response, "1 / 16")

    def test_delete_removes_file(self):
        self.submit(1)
        path = Submission.objects.get().file.path
        Submission.objects.get().delete()
        self.assertFalse(os.path.exists(path))


class AdminTests(ExamTestBase):
    def setUp(self):
        super().setUp()
        self.admin = get_user_model().objects.create_superuser("admin", "a@example.com", "pass")
        student = self.client_class()
        self.login_student(student)
        self.submit(1, pdf_upload("jan.pdf"), client=student)
        self.submit(4, pdf_upload("ola.pdf"), client=student)
        self.client.force_login(self.admin)

    def test_changelist_and_change_page(self):
        response = self.client.get(reverse("admin:exams_exam_changelist"))
        self.assertContains(response, "2 / 16")
        response = self.client.get(reverse("admin:exams_exam_change", args=[self.exam.pk]))
        self.assertContains(response, "Pobierz wszystkie prace")
        self.assertContains(response, "jan.pdf")
        self.assertEqual(self.client.get(reverse("admin:exams_submission_changelist")).status_code, 200)

    def test_create_exam_with_password(self):
        response = self.client.post(reverse("admin:exams_exam_add"), {
            "title": "Nowy", "slug": "nowy", "description": "", "slot_count": 16,
            "is_active": "on", "submissions_open": "on", "new_password": "abc",
            "zip_file": SimpleUploadedFile("Program.zip", b"PK\x05\x06" + b"\0" * 18),
            "submissions-TOTAL_FORMS": 0, "submissions-INITIAL_FORMS": 0,
        })
        self.assertEqual(response.status_code, 302, getattr(response, "context", None) and response.context["adminform"].form.errors)
        exam = Exam.objects.get(slug="nowy")
        self.assertTrue(exam.check_password("abc"))
        self.assertEqual(exam.zip_original_name, "Program.zip")

    def test_create_requires_password(self):
        response = self.client.post(reverse("admin:exams_exam_add"), {
            "title": "Nowy", "slug": "nowy", "slot_count": 16,
            "zip_file": SimpleUploadedFile("Program.zip", b"PK"),
            "submissions-TOTAL_FORMS": 0, "submissions-INITIAL_FORMS": 0,
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn("new_password", response.context["adminform"].form.errors)

    def _change_data(self, **extra):
        subs = list(self.exam.submissions.order_by("slot"))
        data = {
            "title": self.exam.title, "slug": self.exam.slug, "description": "", "slot_count": 16,
            "is_active": "on", "submissions_open": "on", "new_password": "",
            "submissions-TOTAL_FORMS": len(subs), "submissions-INITIAL_FORMS": len(subs),
        }
        for i, s in enumerate(subs):
            data[f"submissions-{i}-id"] = s.pk
            data[f"submissions-{i}-exam"] = self.exam.pk
        data.update(extra)
        return data

    def test_edit_keeps_password_and_zip_when_blank(self):
        zip_name = self.exam.zip_file.name
        response = self.client.post(reverse("admin:exams_exam_change", args=[self.exam.pk]), self._change_data())
        self.assertEqual(response.status_code, 302)
        self.exam.refresh_from_db()
        self.assertTrue(self.exam.check_password("tajne123"))
        self.assertEqual(self.exam.zip_file.name, zip_name)

    def test_change_password_and_zip(self):
        old_path = self.exam.zip_file.path
        response = self.client.post(reverse("admin:exams_exam_change", args=[self.exam.pk]), self._change_data(
            new_password="nowe", zip_file=SimpleUploadedFile("v2.zip", b"PK\x05\x06" + b"\0" * 18),
        ))
        self.assertEqual(response.status_code, 302)
        self.exam.refresh_from_db()
        self.assertTrue(self.exam.check_password("nowe"))
        self.assertEqual(self.exam.zip_original_name, "v2.zip")
        self.assertFalse(os.path.exists(old_path))

    def test_cannot_shrink_slots_below_taken(self):
        response = self.client.post(reverse("admin:exams_exam_change", args=[self.exam.pk]),
                                    self._change_data(slot_count=3))
        self.assertEqual(response.status_code, 200)
        self.assertIn("slot_count", response.context["adminform"].form.errors)

    def test_inline_delete_frees_single_slot(self):
        sub = self.exam.submissions.get(slot=1)
        path = sub.file.path
        response = self.client.post(reverse("admin:exams_exam_change", args=[self.exam.pk]),
                                    self._change_data(**{"submissions-0-DELETE": "on"}))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(list(self.exam.submissions.values_list("slot", flat=True)), [4])
        self.assertFalse(os.path.exists(path))

    def test_download_submissions_zip(self):
        response = self.client.get(reverse("admin:exams_exam_download_submissions", args=[self.exam.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertIn("sprawdzian-cs_", response["Content-Disposition"])
        archive = zipfile.ZipFile(io.BytesIO(b"".join(response.streaming_content)))
        names = archive.namelist()
        folder = names[0].split("/")[0]
        self.assertIn(f"{folder}/nr_01.pdf", names)
        self.assertIn(f"{folder}/nr_04.pdf", names)
        self.assertEqual(archive.read(f"{folder}/nr_01.pdf"), PDF)
        csv_text = archive.read(f"{folder}/lista_prac.csv").decode("utf-8-sig")
        self.assertIn("jan.pdf", csv_text)
        self.assertIn("2;;BRAK PRACY", csv_text)

    def test_download_single_submission_and_zip(self):
        sub = self.exam.submissions.get(slot=4)
        response = self.client.get(reverse("admin:exams_submission_download", args=[sub.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(b"".join(response.streaming_content), PDF)
        response = self.client.get(reverse("admin:exams_exam_download_zip", args=[self.exam.pk]))
        self.assertEqual(response.status_code, 200)

    def test_clear_slots(self):
        paths = [s.file.path for s in self.exam.submissions.all()]
        self.exam.submissions_open = False
        self.exam.save()
        url = reverse("admin:exams_exam_clear_slots", args=[self.exam.pk])
        response = self.client.get(url)
        self.assertContains(response, "Tak, wyczyść sloty")
        self.assertEqual(self.exam.submissions.count(), 2)  # GET niczego nie usuwa
        response = self.client.post(url, {"reopen": "1"})
        self.assertRedirects(response, reverse("admin:exams_exam_changelist"))
        self.assertEqual(self.exam.submissions.count(), 0)
        for p in paths:
            self.assertFalse(os.path.exists(p))
        self.exam.refresh_from_db()
        self.assertTrue(self.exam.submissions_open)
        self.assertTrue(os.path.exists(self.exam.zip_file.path))

    def test_admin_views_require_staff(self):
        self.client.logout()
        for name in ("admin:exams_exam_download_submissions", "admin:exams_exam_clear_slots",
                     "admin:exams_exam_download_zip"):
            response = self.client.get(reverse(name, args=[self.exam.pk]))
            self.assertEqual(response.status_code, 302)
            self.assertIn("/admin/login/", response["Location"])
        response = self.client.post(reverse("admin:exams_exam_clear_slots", args=[self.exam.pk]))
        self.assertEqual(self.exam.submissions.count(), 2)

    def test_delete_exam_removes_files(self):
        paths = [self.exam.zip_file.path] + [s.file.path for s in self.exam.submissions.all()]
        self.exam.delete()
        for p in paths:
            self.assertFalse(os.path.exists(p))


class StaticStorageTests(TestCase):
    def test_path_outside_manifest_does_not_raise(self):
        """jazzmin 3.0.5 wywołuje {% static 'vendor/bootswatch' %} – nie może to wywalić panelu admina."""
        from app.storage import StaticStorage
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "vendor", "bootswatch"))
        storage = StaticStorage(location=root)
        storage.hashed_files = {}
        self.assertEqual(storage.url("vendor/bootswatch"), "/static/vendor/bootswatch")
        with self.assertRaises(ValueError):  # brakujący plik nadal jest błędem
            storage.url("css/brak.css")
        shutil.rmtree(root)
