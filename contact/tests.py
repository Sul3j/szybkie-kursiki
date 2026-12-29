import csv
import io
import smtplib
from datetime import datetime, timedelta, timezone as tz
from io import StringIO
from unittest import mock

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import Client, RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django_otp.oath import totp
from django_otp.plugins.otp_static.models import StaticDevice
from django_otp.plugins.otp_totp.models import TOTPDevice

from main_app.models import Course, Lesson

from .admin import csv_cell
from .dates import months_ago
from .models import ContactMessage, SendAttempt
from .ratelimit import client_ip

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
SEND = "django.core.mail.EmailMessage.send"
XSS = '<script>alert(1)</script><img src=x onerror=alert(2)>'


@override_settings(STORAGES=STORAGES, SECURE_SSL_REDIRECT=False, EMAIL_HOST="smtp.test", ADMIN_2FA_REQUIRED=False)
class Base(TestCase):
    url = "/kontakt/"

    def data(self, **extra):
        return {"topic": "pytanie", "body": "Jak działa pętla for?", "email": "", "dodatkowe": "", **extra}

    def message(self, **extra):
        return ContactMessage.objects.create(**{"topic": "pytanie", "body": "Treść", **extra})

    def lesson(self):
        course = Course.objects.create(title="Kurs Test", slug="kurs-test", is_active=True)
        return Lesson.objects.create(course=course, title="Pętle", slug="petle", order=1)


class FormTests(Base):
    def test_send_with_email(self):
        response = self.client.post(self.url, self.data(email="ola@example.com"), REMOTE_ADDR="203.0.113.7")
        self.assertRedirects(response, "/kontakt/wyslano/")
        m = ContactMessage.objects.get()
        self.assertEqual((m.topic, m.body, m.email, m.status), ("pytanie", "Jak działa pętla for?", "ola@example.com", "nowa"))
        self.assertIsNotNone(m.notified_at)
        self.assertNotIn("203.0.113.7", str(SendAttempt.objects.values()))

    def test_send_without_email(self):
        self.client.post(self.url, self.data())
        self.assertEqual(ContactMessage.objects.get().email, "")

    def test_invalid_data(self):
        for bad, text in [
            ({"topic": ""}, "Wybierz temat"), ({"topic": "xyz"}, "Wybierz temat"), ({"body": "  \n "}, "Napisz treść"),
            ({"body": "x" * 3001}, "za długa"), ({"email": "zly"}, "Popraw adres"),
            ({"email": "a@example.com\nBcc: b@example.com"}, "Popraw adres"),
        ]:
            with self.subTest(bad):
                response = self.client.post(self.url, self.data(**bad))
                self.assertContains(response, text, status_code=400)
                self.assertContains(response, 'aria-invalid="true"', status_code=400)
        self.assertFalse(ContactMessage.objects.exists())

    def test_limit_counts_newline_as_one_character(self):
        self.client.post(self.url, self.data(body="a\r\n" * 1499 + "aa"))
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_csrf_required(self):
        client = Client(enforce_csrf_checks=True)
        self.assertContains(client.post(self.url, self.data()), "Formularz nie został wysłany", status_code=403)
        client.get(self.url)
        token = client.cookies["csrftoken"].value
        self.assertEqual(client.post(self.url, self.data(csrfmiddlewaretoken=token)).status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_honeypot(self):
        response = self.client.post(self.url, self.data(dodatkowe="http://spam"))
        self.assertContains(response, "wyślij jeszcze raz", status_code=400)
        self.assertContains(response, "Jak działa pętla for?", status_code=400)  # tekst człowieka nie ginie
        self.assertNotContains(response, "http://spam", status_code=400)
        self.assertFalse(ContactMessage.objects.exists())

    def test_form_page_content(self):
        response = self.client.get(self.url)
        for text in ("Szymon Sulejczak", "Podaj tylko, jeśli chcesz odpowiedź", "prawo do sprzeciwu", "/kontakt/regulamin/", "6 miesięcy"):
            self.assertContains(response, text)
        self.assertNotContains(response, 'type="checkbox"')
        self.assertIn("no-store", response["Cache-Control"])

    def test_home_page_form(self):
        for slug in ("podstawy-python", "kurs-html", "kurs-css", "kurs-javascript", "bazy-danych", "inf-03", "algorytmika"):
            Course.objects.create(title=slug, slug=slug, is_active=True)
        client = Client(enforce_csrf_checks=True)
        page = client.get("/")
        html = page.content.decode()
        self.assertLess(html.index('action="/kontakt/"'), html.index("</main>"))
        self.assertContains(page, "prawo do sprzeciwu")
        self.assertContains(page, "6 miesięcy")
        token = client.cookies["csrftoken"].value
        self.assertContains(client.post(self.url, self.data(body="", csrfmiddlewaretoken=token)), "Napisz treść", status_code=400)
        self.assertRedirects(client.post(self.url, self.data(csrfmiddlewaretoken=token)), "/kontakt/wyslano/")

    def test_documents(self):
        self.assertContains(self.client.get("/kontakt/regulamin/"), "Reklamacje")
        policy = self.client.get("/polityka-prywatnosci/")
        self.assertContains(policy, "Prezesa Urzędu Ochrony Danych Osobowych")
        self.assertNotContains(policy, "Nie zbieramy bezpośrednio")
        with override_settings(CONTACT_PROVIDER_ADDRESS="ul. Testowa 1"):
            self.assertContains(self.client.get("/kontakt/regulamin/"), "ul. Testowa 1")


class LessonPathTests(Base):
    def test_lesson_link_and_path_saved(self):
        path = self.lesson().get_absolute_url()
        self.assertContains(self.client.get(path), "/kontakt/?strona=" + path)
        response = self.client.get(self.url, {"strona": path})
        self.assertContains(response, "Pętle (Kurs Test)")
        self.assertContains(response, 'value="blad" id="id_topic_0" checked')
        self.client.post(self.url, self.data(strona=path))
        self.assertEqual(ContactMessage.objects.get().page_path, path)

    def test_foreign_paths_rejected(self):
        path = self.lesson().get_absolute_url()
        bad = ["https://zla.pl" + path, "//zla.pl" + path, "/\\zla.pl", "javascript:alert(1)", "/admin/", "/course/a/b/",
               "/" + "a" * 400, "http://[", path + "\n", "/course/kurs-test/petle/<script>"]
        for value in bad:
            with self.subTest(value):
                self.assertEqual(self.client.get(self.url, {"strona": value}).context["lesson_path"], "")
                self.client.post(self.url, self.data(strona=value))
                self.assertEqual(ContactMessage.objects.first().page_path, "")
                SendAttempt.objects.all().delete()


@override_settings(CONTACT_RATE_LIMIT=3)
class RateLimitTests(Base):
    def send(self, ip):
        # jak na produkcji: połączenie z sieci Dockera, adres klienta w X-Real-IP
        return self.client.post(self.url, self.data(), REMOTE_ADDR="192.168.80.1", HTTP_X_REAL_IP=ip).status_code

    def test_limit_per_address(self):
        self.assertEqual([self.send("203.0.113.1") for _ in range(4)], [302, 302, 302, 429])
        self.assertEqual(self.send("203.0.113.2"), 302)
        self.assertEqual(ContactMessage.objects.count(), 4)

    def test_limit_expires_and_hashes_are_deleted(self):
        for _ in range(3):
            self.send("203.0.113.1")
        SendAttempt.objects.update(created_at=timezone.now() - timedelta(minutes=61))
        self.assertEqual(self.send("203.0.113.1"), 302)
        self.assertEqual(SendAttempt.objects.count(), 1)

    def test_ipv6_network_counts_as_one(self):
        self.assertEqual([self.send(f"2001:db8:1:2::{i}") for i in range(1, 5)], [302, 302, 302, 429])

    def test_client_ip(self):
        def ip(**meta):
            return str(client_ip(RequestFactory().get("/", **meta)))
        self.assertEqual(ip(REMOTE_ADDR="198.51.100.9", HTTP_X_REAL_IP="1.2.3.4"), "198.51.100.9")
        self.assertEqual(ip(REMOTE_ADDR="192.168.80.1", HTTP_X_REAL_IP="1.2.3.4"), "1.2.3.4")
        self.assertEqual(ip(REMOTE_ADDR="192.168.80.1", HTTP_X_FORWARDED_FOR="1.2.3.4"), "192.168.80.1")


class NotificationTests(Base):
    def test_only_topic_and_link(self):
        self.client.post(self.url, self.data(body="TAJNA TREŚĆ", email="ola@example.com"))
        sent = mail.outbox[0]
        raw = sent.message().as_string() + sent.subject + sent.body
        self.assertEqual(sent.to, ["kontakt@szybkie-kursiki.pl"])
        self.assertEqual(sent.subject, "Nowa wiadomość: Pytanie")
        self.assertIn(f"/admin/contact/contactmessage/{ContactMessage.objects.get().pk}/change/", sent.body)
        self.assertNotIn("TAJNA", raw)
        self.assertNotIn("ola@example.com", raw)

    def test_mail_failure_keeps_message_and_is_retried(self):
        errors = [smtplib.SMTPRecipientsRefused({"ola@example.com": (550, b"x")}), TimeoutError(), ConnectionRefusedError()]
        for error in errors:
            with self.subTest(error), mock.patch(SEND, side_effect=error), self.assertLogs("contact.notifications") as logs:
                response = self.client.post(self.url, self.data(body="TAJNA", email="ola@example.com"))
                self.assertEqual(response.status_code, 302)
            self.assertNotIn("ola@example.com", str(logs.output))
            self.assertNotIn("TAJNA", str(logs.output))
        self.assertEqual(ContactMessage.objects.filter(notified_at=None).count(), 3)
        call_command("contact_cleanup", stdout=StringIO())
        self.assertEqual(len(mail.outbox), 3)
        self.assertFalse(ContactMessage.objects.filter(notified_at=None).exists())

    @override_settings(EMAIL_HOST="")
    def test_no_mail_configuration(self):
        with self.assertLogs("contact.notifications"):
            self.assertEqual(self.client.post(self.url, self.data()).status_code, 302)
        self.assertEqual(ContactMessage.objects.count(), 1)


class AdminTests(Base):
    list_url = "/admin/contact/contactmessage/"

    def setUp(self):
        self.user = get_user_model().objects.create_superuser("szef", password="haslo-Testowe-1")
        self.client.force_login(self.user)

    def change_url(self, m):
        return reverse("admin:contact_contactmessage_change", args=[m.pk])

    def test_requires_login(self):
        m = self.message(email="ola@example.com")
        anonymous, plain = Client(), Client()
        plain.force_login(get_user_model().objects.create_user("uczen"))
        limited = Client()  # dostęp do panelu, ale bez uprawnień do wiadomości
        limited.force_login(get_user_model().objects.create_user("redaktor", is_staff=True))
        for url in (self.list_url, self.change_url(m), reverse("admin:contact_search"), reverse("admin:contact_export"),
                    reverse("admin:contact_delete_address")):
            for client in (anonymous, plain):
                with self.subTest(url):
                    self.assertRedirects(client.post(url, {"email": m.email, "q": "a", "potwierdzam": "tak"}),
                                         f"/admin/login/?next={url}", fetch_redirect_response=False)
            self.assertEqual(limited.post(url, {"email": m.email, "q": "a", "potwierdzam": "tak"}).status_code, 403)
        self.assertEqual(ContactMessage.objects.count(), 1)

    def test_xss_is_escaped_everywhere(self):
        m = self.message(body=XSS, note=XSS, email="ola@example.com")
        pages = [self.client.get(self.list_url), self.client.get(self.change_url(m)),
                 self.client.post(reverse("admin:contact_search"), {"q": "<script>"}),
                 self.client.post(reverse("admin:contact_delete_address"), {"email": m.email}),
                 self.client.get(reverse("admin:contact_contactmessage_delete", args=[m.pk]))]
        for page in pages:
            self.assertEqual(page.status_code, 200)
            self.assertNotContains(page, "<script>alert(1)")
            self.assertNotContains(page, "<img src=x")
        for page in pages[:4]:
            self.assertContains(page, "&lt;script&gt;")

    def test_list_filters_counters_and_reminder(self):
        self.message()
        old = self.message(created_at=timezone.now() - timedelta(days=200), status="w_toku")
        self.message(created_at=timezone.now() - timedelta(days=200), status="zamknieta")
        for url in (self.list_url, "/admin/"):
            self.assertContains(self.client.get(url), "Nowe wiadomości: <strong>1</strong>")
            self.assertContains(self.client.get(url), "ponad 6 miesięcy: <strong>1</strong>")
        self.assertEqual(list(self.client.get(self.list_url + "?zalegle=1").context["cl"].queryset), [old])
        self.assertEqual(self.client.get(self.list_url + "?status__exact=nowa").context["cl"].result_count, 1)

    def test_status_sets_and_clears_closed_at(self):
        m = self.message()
        for status, closed in (("zamknieta", True), ("w_toku", False)):
            self.client.post(self.change_url(m), {"status": status, "note": "n", "body": "podmiana"})
            m.refresh_from_db()
            self.assertEqual((m.status, m.closed_at is not None, m.note, m.body), (status, closed, "n", "Treść"))
        m.status = "zamknieta"
        m.save(update_fields=["status"])
        m.refresh_from_db()
        first = m.closed_at
        self.assertIsNotNone(first)
        m.note = "x"
        m.save()
        self.assertEqual(m.closed_at, first)

    def test_search_uses_post_only(self):
        self.message(email="ola@example.com")
        self.message(body="inna sprawa")
        url = reverse("admin:contact_search")
        self.assertIsNone(self.client.get(url + "?q=ola").context["results"])
        self.assertEqual(len(self.client.post(url, {"q": "OLA@example.com"}).context["results"]), 1)
        self.assertEqual(len(self.client.post(url, {"q": "sprawa"}).context["results"]), 1)
        # lista bez wyszukiwarki GET (pola w górnym pasku Jazzmina szukają tylko kursów i lekcji)
        self.assertFalse(self.client.get(self.list_url).context["cl"].search_fields)

    def test_export_one_address_without_formulas(self):
        self.message(email="Ola@example.com", body='=HYPERLINK("http://zla.pl")', note="@SUM(1)")
        self.message(email="ola@example.com", body="Zwykła; treść\nz nową linią")
        self.message(email="xola@example.com", body="OBCA")
        url = reverse("admin:contact_export")
        self.assertEqual(self.client.get(url).status_code, 405)
        response = self.client.post(url, {"email": "ola@example.com"})
        rows = list(csv.reader(io.StringIO(response.content.decode("utf-8-sig")), delimiter=";"))
        self.assertEqual(len(rows), 3)
        self.assertEqual((rows[1][5], rows[1][8]), ('\'=HYPERLINK("http://zla.pl")', "'@SUM(1)"))
        self.assertEqual(rows[2][5], "Zwykła; treść\nz nową linią")
        self.assertNotIn("ola", response["Content-Disposition"])
        self.assertEqual(len(self.client.post(url, {"email": ""}).content.decode().splitlines()), 1)

    def test_delete_address_needs_confirmation_and_leaves_no_personal_data(self):
        self.message(email="ola@example.com", body="TAJNE")
        other = self.message(email="jan@example.com")
        url = reverse("admin:contact_delete_address")
        self.client.post(url, {"email": "ola@example.com"})
        self.assertEqual(ContactMessage.objects.count(), 2)
        self.client.post(url, {"email": "", "potwierdzam": "tak"})
        self.assertEqual(ContactMessage.objects.count(), 2)
        self.client.post(url, {"email": "ola@example.com", "potwierdzam": "tak"})
        self.assertEqual(list(ContactMessage.objects.all()), [other])
        entry = LogEntry.objects.get()
        self.assertNotIn("ola", entry.object_repr + entry.change_message)
        self.assertNotIn("TAJNE", entry.object_repr + entry.change_message)


class CsvCellTests(SimpleTestCase):
    def test_prefix(self):
        for bad in ("=1", "+1", "-1", "@a", "\t=1", "\r=1", "  =1", "\n=1", "＝1"):
            self.assertTrue(csv_cell(bad).startswith("'"), repr(bad))
        self.assertEqual(csv_cell("a=1"), "a=1")


class RetentionTests(Base):
    def test_cleanup(self):
        now = timezone.now()
        old = self.message(status="zamknieta", closed_at=now - timedelta(days=190), body="TAJNE")
        keep = [self.message(status="zamknieta", closed_at=now - timedelta(days=170), created_at=now - timedelta(days=400)),
                self.message(status="w_toku", created_at=now - timedelta(days=400))]
        SendAttempt.objects.create(key="x", created_at=now - timedelta(hours=2))
        out = StringIO()
        call_command("contact_cleanup", "--dry-run", stdout=out)
        self.assertIn(f"Do usunięcia: {old.pk}.", out.getvalue())
        self.assertNotIn("TAJNE", out.getvalue())
        self.assertEqual((ContactMessage.objects.count(), SendAttempt.objects.count(), len(mail.outbox)), (3, 1, 0))
        call_command("contact_cleanup", stdout=out)
        self.assertCountEqual(ContactMessage.objects.all(), keep)
        self.assertFalse(SendAttempt.objects.exists())

    def test_months_ago(self):
        def day(*d):
            return datetime(*d, tzinfo=tz.utc)
        self.assertEqual(months_ago(6, day(2026, 8, 31)), day(2026, 2, 28))
        self.assertEqual(months_ago(6, day(2028, 8, 31)), day(2028, 2, 29))
        self.assertEqual(months_ago(6, day(2026, 6, 15)), day(2025, 12, 15))


class TwoFactorTests(Base):
    login_url = "/admin/login/"

    def setUp(self):
        self.user = get_user_model().objects.create_superuser("szef", password="haslo-Testowe-1")

    def login(self, token="", client=None):
        return (client or self.client).post(self.login_url, {
            "username": "szef", "password": "haslo-Testowe-1", "otp_token": token, "next": "/admin/"})

    def device(self):
        return TOTPDevice.objects.create(user=self.user, name="Telefon")

    def test_without_device(self):
        self.assertEqual(self.login().status_code, 302)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertLessEqual(self.client.session.get_expiry_age(), 12 * 3600)

    @override_settings(ADMIN_2FA_REQUIRED=True)
    def test_required_blocks_account_without_device(self):
        self.assertContains(self.login(), "nie ma włączonego 2FA")
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/admin/").status_code, 302)

    def test_code_needed_when_device_exists(self):
        device = self.device()
        self.assertContains(self.login(), "Podaj aktualny kod")
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.client.force_login(self.user)  # sesja z samym hasłem, np. sprzed włączenia 2FA
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        device.refresh_from_db()
        device.throttle_reset()
        code = f"{totp(device.bin_key):06d}"
        self.assertEqual(self.login(code).status_code, 302)
        self.assertEqual(self.client.get("/admin/").status_code, 200)
        self.assertContains(self.login(code, Client()), "Podaj aktualny kod")  # kod działa raz

    def test_wrong_password_does_not_reveal_2fa(self):
        self.device()
        response = self.client.post(self.login_url, {"username": "szef", "password": "zle", "otp_token": "1"})
        self.assertNotContains(response, "Podaj aktualny kod")

    def test_setup_command_and_backup_codes(self):
        def code(_):
            return f"{totp(TOTPDevice.objects.get().bin_key):06d}"
        out = StringIO()
        with mock.patch("builtins.input", side_effect=code):
            call_command("admin_2fa", "szef", stdout=out)
        self.assertTrue(TOTPDevice.objects.get().confirmed)
        tokens = [t.token for t in StaticDevice.objects.get().token_set.all()]
        self.assertEqual(len(tokens), 10)
        self.assertIn(tokens[0], out.getvalue())
        self.assertEqual(self.login(tokens[0]).status_code, 302)
        self.assertEqual(StaticDevice.objects.get().token_set.count(), 9)
        call_command("admin_2fa", "szef", "--wylacz", stdout=out)
        self.assertFalse(TOTPDevice.objects.exists())

    def test_failed_setup_changes_nothing(self):
        old = self.device()
        with mock.patch("builtins.input", return_value="abc"), self.assertRaisesMessage(Exception, "Nic nie zmieniono"):
            call_command("admin_2fa", "szef", stdout=StringIO())
        self.assertEqual(list(TOTPDevice.objects.all()), [old])
