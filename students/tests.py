import json
import uuid
from datetime import timedelta
from unittest import mock

from django.contrib.admin.models import LogEntry
from django.contrib.auth import get_user_model
from django.contrib.sessions.models import Session
from django.test import Client, TestCase, override_settings
from django.utils import timezone
from django_otp.oath import totp
from django_otp.plugins.otp_totp.models import TOTPDevice

from . import accounts, sessions
from .models import LoginFailure, ProgressEvent, SchoolClass, Student

SQL = "https://sql-playground.szybkie-kursiki.pl"
CODE = "https://code-lab.szybkie-kursiki.pl"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
NEW = "Zielony-Rower-7"


@override_settings(STORAGES=STORAGES, SECURE_SSL_REDIRECT=False, DEBUG=False, ADMIN_2FA_REQUIRED=False,
                   STUDENT_ACCOUNTS_ENABLED=True,
                   PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
                   STUDENT_TOOL_ORIGINS={"sql-playground": SQL, "code-lab": CODE})
class Base(TestCase):
    def setUp(self):
        self.klass = SchoolClass.objects.create(name="3tpi")
        (self.ann, self.ann_pw), (self.bob, self.bob_pw) = accounts.create_students(self.klass, [("AG", 12), ("BK", 13)])

    def ready(self, student):
        student.must_change_password = False
        student.save()
        return student

    def sign_in(self, student, password, client=None, **extra):
        return (client or self.client).post("/konto/logowanie/", {"login": student.user.username, "password": password, **extra})

    def signed_in(self, student, password):
        self.ready(student)
        client = Client()
        self.assertEqual(self.sign_in(student, password, client).status_code, 302)
        return client

    def event(self, **extra):
        return {"v": 1, "id": str(uuid.uuid4()), "tool": "sql-playground", "task": "s1", "status": "completed",
                "score": 1, "maxScore": 1, **extra}

    def send(self, client, account, *events, origin=SQL, content_type="application/json", **extra):
        headers = {"Origin": origin} if origin else {}
        return client.post("/api/v1/events", json.dumps({"account": account, "events": events, **extra}),
                           content_type=content_type, headers=headers)

    def get(self, client, path, origin=SQL):
        return client.get(f"/api/v1/{path}", headers={"Origin": origin} if origin else {})


class AccountTests(Base):
    def test_only_hash_is_stored(self):
        self.assertNotIn(self.ann_pw, str(list(get_user_model().objects.values())) + str(list(Student.objects.values())))
        self.assertTrue(self.ann.user.check_password(self.ann_pw))
        self.assertFalse(self.ann.user.is_staff)
        self.assertRegex(self.ann.user.username, r"^[a-z]+\d{2,4}$")

    def test_word_list_is_ascii_and_unique(self):
        self.assertTrue(all(w.isascii() and w.isalpha() for w in accounts.WORDS))
        self.assertEqual(len(accounts.WORDS), len(set(accounts.WORDS)))

    def test_roster(self):
        self.assertEqual(accounts.parse_roster("AG, 12\n\n ż.ł. ; 3\nBK\t7"), [("AG", 12), ("ŻŁ", 3), ("BK", 7)])
        for bad in ("", "Anna Nowak, 3", "Nowak, 3", "AG 12", "AG, 0", "AG, 100", "AG,1\nBK,1", "=A,1"):
            with self.subTest(bad), self.assertRaises(accounts.RosterError):
                accounts.parse_roster(bad)
        with self.assertRaises(accounts.RosterError):
            accounts.parse_roster("CD, 12", taken_numbers=[12])

    def test_first_login_forces_password_change(self):
        response = self.sign_in(self.ann, self.ann_pw, next=f"{SQL}/#/zadania/select")
        self.assertTrue(response.url.startswith("/konto/haslo/?next="))
        self.assertRedirects(self.client.get("/konto/"), "/konto/haslo/")
        self.assertIsNone(self.get(self.client, "me").json()["student"])
        self.assertEqual(self.send(self.client, self.ann.user.username, self.event()).status_code, 401)
        self.assertContains(self.client.post("/konto/haslo/", {"new": self.ann_pw, "repeat": self.ann_pw}), "inne hasło", status_code=400)
        self.assertEqual(self.client.post("/konto/haslo/", {"new": "12345678", "repeat": "12345678"}).status_code, 400)
        response = self.client.post("/konto/haslo/", {"new": NEW, "repeat": NEW, "next": f"{SQL}/#/zadania/select"})
        self.assertEqual(response.url, f"{SQL}/#/zadania/select")
        self.assertEqual(self.get(self.client, "me").json(), {"student": {"login": self.ann.user.username}})
        self.assertEqual(self.sign_in(self.ann, self.ann_pw, Client()).status_code, 400)

    def test_later_change_needs_current_password(self):
        client = self.signed_in(self.ann, self.ann_pw)
        self.assertEqual(client.post("/konto/haslo/", {"new": NEW, "repeat": NEW}).status_code, 400)
        self.assertEqual(client.post("/konto/haslo/", {"current": self.ann_pw, "new": NEW, "repeat": NEW}).status_code, 302)

    def test_return_address(self):
        self.ready(self.ann)
        for good in (f"{SQL}/", f"{SQL}/?a=1#/zadania", "/courses/"):
            with self.subTest(good):
                self.assertEqual(self.sign_in(self.ann, self.ann_pw, Client(), next=good).url, good)
        for bad in ("https://evil.example/", "//evil.example", "/\\evil.example", "javascript:alert(1)", f"{SQL}.evil.example/",
                    f"{SQL}@evil.example/", "https://evil.example\\@sql-playground.szybkie-kursiki.pl/", SQL.replace("https", "http") + "/",
                    "https://net-lab.szybkie-kursiki.pl/", "https://inny.szybkie-kursiki.pl/", f"{SQL}:8443/", "https:///evil.example"):
            with self.subTest(bad):
                self.assertEqual(self.sign_in(self.ann, self.ann_pw, Client(), next=bad).url, "/konto/")

    def test_teacher_cannot_use_student_login(self):
        get_user_model().objects.create_superuser("szef", password=NEW)
        response = self.client.post("/konto/logowanie/", {"login": "szef", "password": NEW})
        self.assertContains(response, "niepoprawne", status_code=400)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_student_cannot_enter_admin(self):
        client = self.signed_in(self.ann, self.ann_pw)
        for path in ("", "students/schoolclass/", f"students/schoolclass/{self.klass.pk}/postepy/", "students/schoolclass/zadania/",
                     f"students/student/{self.bob.pk}/historia/", f"students/schoolclass/{self.klass.pk}/postepy/?csv=1"):
            self.assertEqual(client.get(f"/admin/{path}").status_code, 302, path)
        response = client.post(f"/admin/students/schoolclass/{self.klass.pk}/akcja/", {"akcja": "eksport", "uczen": self.bob.pk})
        self.assertEqual(response.status_code, 302)

    def test_idle_session_ends_and_cookie_is_session_only(self):
        client = self.signed_in(self.ann, self.ann_pw)
        self.assertEqual(client.cookies["sessionid"]["max-age"], "")
        self.assertTrue(client.cookies["sessionid"]["httponly"])
        self.assertEqual(client.cookies["sessionid"]["samesite"], "Lax")
        self.assertEqual(client.cookies["sessionid"]["domain"], "")
        with mock.patch.object(sessions.time, "time", return_value=timezone.now().timestamp() + 2 * 3600 + 5):
            self.assertIsNone(self.get(client, "me").json()["student"])
        self.assertIsNone(self.get(client, "me").json()["student"])

    def test_logout_kills_session_on_server(self):
        client = self.signed_in(self.ann, self.ann_pw)
        stolen = Client()
        stolen.cookies["sessionid"] = client.cookies["sessionid"].value
        self.assertIsNotNone(self.get(stolen, "me", CODE).json()["student"])
        client.post("/api/v1/logout", "{}", content_type="application/json", headers={"Origin": SQL})
        self.assertIsNone(self.get(stolen, "me", CODE).json()["student"])
        self.assertFalse(Session.objects.filter(session_key=stolen.cookies["sessionid"].value).exists())

    def test_password_reset_ends_sessions(self):
        client = self.signed_in(self.ann, self.ann_pw)
        accounts.reset_passwords([self.ann])
        self.assertIsNone(self.get(client, "me").json()["student"])

    def test_signed_out_page_clears_tools(self):
        response = self.client.get("/konto/wylogowano/", {"next": f"{SQL}/"})
        self.assertContains(response, f'src="{SQL}/sk-wyloguj.html"')
        self.assertContains(response, "Wróć do: SQL Playground")

    def test_guest_pages_do_not_depend_on_session(self):
        response = self.client.get("/konto/dane/")
        self.assertNotIn("Cookie", response.get("Vary", ""))
        self.assertFalse(response.cookies)


class ThrottleTests(Base):
    def fail(self, student, times, ip="203.0.113.5"):
        for _ in range(times):
            response = self.client.post("/konto/logowanie/", {"login": student.user.username, "password": "zle"}, REMOTE_ADDR=ip)
        return response

    def test_one_student_does_not_block_the_classroom(self):
        self.assertEqual(self.fail(self.ann, 5).status_code, 400)
        self.assertEqual(self.fail(self.ann, 1).status_code, 429)
        self.assertEqual(self.sign_in(self.ann, self.ann_pw).status_code, 302)  # inny adres (127.0.0.1)
        ok = Client().post("/konto/logowanie/", {"login": self.bob.user.username, "password": self.bob_pw}, REMOTE_ADDR="203.0.113.5")
        self.assertEqual(ok.status_code, 302)

    def test_wait_ends(self):
        self.fail(self.ann, 5)
        LoginFailure.objects.update(created_at=timezone.now() - timedelta(seconds=31))
        self.assertEqual(self.sign_in(self.ann, self.ann_pw).status_code, 302)

    def test_many_failures_from_one_ip(self):
        self.fail(self.ann, 1)
        row = LoginFailure.objects.get()
        LoginFailure.objects.bulk_create([LoginFailure(pair_key=f"p{i}", login_key=f"l{i}", ip_key=row.ip_key) for i in range(150)])
        self.assertEqual(self.fail(self.ann, 1).status_code, 429)
        ok = Client().post("/konto/logowanie/", {"login": self.bob.user.username, "password": self.bob_pw}, REMOTE_ADDR="203.0.113.5")
        self.assertEqual(ok.status_code, 302)

    def test_no_login_or_ip_in_database(self):
        self.fail(self.ann, 1)
        text = str(list(LoginFailure.objects.values()))
        self.assertNotIn(self.ann.user.username, text)
        self.assertNotIn("203.0.113.5", text)


class DisabledTests(Base):
    """STUDENT_ACCOUNTS_ENABLED=0: uczniowie nie widzą kont, dane i panel zostają."""
    def test_hidden(self):
        client = self.signed_in(self.ann, self.ann_pw)
        self.assertContains(self.client.get("/polityka-prywatnosci/"), "/konto/")
        with override_settings(STUDENT_ACCOUNTS_ENABLED=False):
            for path in ("", "logowanie/", "haslo/", "wylogowano/", "dane/"):
                self.assertEqual(client.get(f"/konto/{path}").status_code, 404, path)
            self.assertEqual(self.sign_in(self.ann, self.ann_pw, Client()).status_code, 404)
            for path in ("/", "/polityka-prywatnosci/"):
                response = self.client.get(path)
                self.assertNotContains(response, "/konto/")
                self.assertNotContains(response, "ucznia i")
            response = self.get(client, "me")
            self.assertEqual((response.status_code, response.json()), (200, {"accounts": False}))
            self.assertEqual(response["Access-Control-Allow-Origin"], SQL)
            self.assertEqual(self.get(client, "progress").status_code, 503)
            self.assertEqual(self.send(client, self.ann.user.username, self.event()).status_code, 503)
        self.assertEqual(Student.objects.count(), 2)
        self.assertEqual(client.get("/konto/").status_code, 200)


class ApiTests(Base):
    def setUp(self):
        super().setUp()
        self.a = self.signed_in(self.ann, self.ann_pw)
        self.login = self.ann.user.username

    def test_guest(self):
        self.assertEqual(self.get(Client(), "me").json(), {"student": None})
        self.assertEqual(self.get(Client(), "progress").status_code, 401)
        self.assertEqual(self.send(Client(), self.login, self.event()).status_code, 401)

    def test_save_and_read(self):
        before = timezone.now()
        event = self.event(created_at="2001-01-01", student=self.bob.pk, source="server")
        response = self.send(self.a, self.login, event, self.event(task="s2", status="attempted", score=0))
        self.assertEqual(response.json()["accepted"][0], event["id"])
        saved = ProgressEvent.objects.get(event_id=event["id"])
        self.assertEqual((saved.student, saved.source), (self.ann, "browser"))
        self.assertGreaterEqual(saved.created_at, before)
        data = self.get(self.a, "progress").json()
        self.assertEqual(data["tasks"]["s1"], {"status": "completed", "attempts": 1, "score": 1.0, "maxScore": 1.0})
        self.assertEqual(data["tasks"]["s2"]["status"], "attempted")

    def test_api_exposes_only_login(self):
        self.send(self.a, self.login, self.event())
        text = self.get(self.a, "me").content.decode() + self.get(self.a, "progress").content.decode()
        for private in ("AG", "3tpi", "12", "BK", self.bob.user.username):
            if private not in self.login:
                self.assertNotIn(private, text)

    def test_repeated_event_is_not_duplicated(self):
        event = self.event()
        for _ in range(3):
            response = self.send(self.a, self.login, event, event)
            self.assertEqual(response.status_code, 200)
        self.assertEqual(ProgressEvent.objects.count(), 1)

    def test_students_are_separate(self):
        event = self.event()
        self.send(self.a, self.login, event)
        b = self.signed_in(self.bob, self.bob_pw)
        self.assertEqual(self.get(b, "progress").json()["tasks"], {})
        self.assertEqual(self.send(b, self.login, self.event()).status_code, 409)  # kolejka poprzedniego ucznia
        self.send(b, self.bob.user.username, {**event, "status": "attempted", "score": 0})  # to samo id u innego ucznia
        self.assertEqual(ProgressEvent.objects.get(student=self.ann).status, "completed")

    def test_origin(self):
        for bad in (None, "null", "https://evil.example", "https://szybkie-kursiki.pl", "https://web-academy.szybkie-kursiki.pl",
                    SQL + ".evil.example", SQL.replace("https", "http"), SQL + "/"):
            with self.subTest(bad):
                response = self.send(self.a, self.login, self.event(), origin=bad)
                self.assertEqual(response.status_code, 403)
                self.assertNotIn("Access-Control-Allow-Origin", response)
                self.assertEqual(self.get(self.a, "me", bad).status_code, 403)
                out = self.a.post("/api/v1/logout", "{}", content_type="application/json", headers={"Origin": bad} if bad else {})
                self.assertEqual(out.status_code, 403)
        self.assertFalse(ProgressEvent.objects.exists())
        self.assertIsNotNone(self.get(self.a, "me").json()["student"])

    def test_cors_headers(self):
        response = self.get(self.a, "me")
        self.assertEqual(response["Access-Control-Allow-Origin"], SQL)
        self.assertEqual(response["Access-Control-Allow-Credentials"], "true")
        self.assertIn("Origin", response["Vary"])
        self.assertEqual(response["Cache-Control"], "no-store")
        pre = self.a.options("/api/v1/events", headers={"Origin": SQL, "Access-Control-Request-Method": "POST"})
        self.assertEqual((pre.status_code, pre["Access-Control-Allow-Headers"]), (204, "Content-Type"))
        bad = self.a.options("/api/v1/events", headers={"Origin": "https://evil.example"})
        self.assertEqual(bad.status_code, 403)
        self.assertNotIn("Access-Control-Allow-Origin", bad)

    def test_simple_request_is_refused(self):
        self.assertEqual(self.send(self.a, self.login, self.event(), content_type="text/plain").status_code, 415)

    def test_tool_comes_from_origin(self):
        response = self.send(self.a, self.login, self.event(tool="code-lab"))
        self.assertEqual(response.json()["rejected"][0]["error"], "tool")
        self.send(self.a, self.login, self.event())
        self.assertEqual(self.get(self.a, "progress", CODE).json()["tasks"], {})

    def test_bad_events(self):
        bad = [{"id": "x"}, {"id": None}, {"task": ""}, {"task": "<b>"}, {"task": "Jan Kowalski"}, {"task": 1}, {"task": "a" * 101},
               {"status": "done"}, {"status": []}, {"v": 2}, {"v": True}, {"v": []}, {"score": 2}, {"score": -1}, {"score": "1"},
               {"score": None}, {"score": True}, {"maxScore": 1e9}]
        response = self.send(self.a, self.login, *[self.event(**b) for b in bad], 5, None, [])
        self.assertEqual((response.status_code, response.json()["accepted"], len(response.json()["rejected"])), (200, [], len(bad) + 3))
        for body in (" ", "[]", "{", "null", '{"account": "a", "events": {}}', '{"account":"a","events":[]}', "[" * 5000):
            r = self.a.post("/api/v1/events", body, content_type="application/json", headers={"Origin": SQL})
            self.assertEqual(r.status_code, 400, body[:20])
        r = self.a.post("/api/v1/events", '{"account":"%s","events":[{"score":NaN}]}' % self.login, content_type="application/json", headers={"Origin": SQL})
        self.assertEqual(r.json()["accepted"], [])

    @override_settings(STUDENT_EVENTS_PER_DAY=3)
    def test_daily_limit(self):
        self.send(self.a, self.login, self.event(), self.event())
        self.assertEqual(self.send(self.a, self.login, self.event(), self.event()).status_code, 429)

    def test_self_checked_and_imported(self):
        self.send(self.a, self.login, self.event(check="self", imported=True), self.event(check="server"))
        self.assertEqual(set(ProgressEvent.objects.values_list("source", "imported")), {("self", True), ("browser", False)})


class PanelTests(Base):
    def setUp(self):
        super().setUp()
        self.teacher = get_user_model().objects.create_superuser("szef", password=NEW)
        self.device = TOTPDevice.objects.create(user=self.teacher, name="Telefon")
        self.assertEqual(self.client.post("/admin/login/", {
            "username": "szef", "password": NEW, "otp_token": f"{totp(self.device.bin_key):06d}", "next": "/admin/"}).status_code, 302)
        self.url = f"/admin/students/schoolclass/{self.klass.pk}/"

    def add(self, student, task="s1", status="completed", **extra):
        return ProgressEvent.objects.create(student=student, event_id=uuid.uuid4(), tool="sql-playground", task_id=task,
                                            status=status, schema_version=1, **extra)

    def action(self, name, *students, **extra):
        return self.client.post(self.url + "akcja/", {"akcja": name, "uczen": [s.pk for s in students], **extra})

    def test_needs_2fa(self):
        self.device.delete()
        client = Client()
        client.force_login(self.teacher)
        self.assertContains(client.get("/admin/"), "po zalogowaniu z kodem 2FA")
        for path in (self.url + "postepy/", self.url + "dodaj/", "/admin/students/schoolclass/", "/admin/students/schoolclass/zadania/",
                     "/admin/students/student/", f"/admin/students/student/{self.ann.pk}/historia/"):
            self.assertEqual(client.get(path).status_code, 403, path)
        self.assertEqual(client.post(self.url + "akcja/", {"akcja": "usun", "uczen": self.ann.pk, "potwierdzam": "tak"}).status_code, 403)

    def test_staff_without_permissions(self):
        helper = get_user_model().objects.create_user("pomoc", password=NEW, is_staff=True)
        device = TOTPDevice.objects.create(user=helper, name="Telefon")
        client = Client()
        client.post("/admin/login/", {"username": "pomoc", "password": NEW, "otp_token": f"{totp(device.bin_key):06d}", "next": "/admin/"})
        self.assertEqual(client.get("/admin/").status_code, 200)
        self.assertEqual(client.get(self.url + "postepy/").status_code, 403)

    def test_students_hidden_in_user_admin(self):
        self.assertNotContains(self.client.get("/admin/auth/user/"), self.ann.user.username)
        self.assertEqual(self.client.get(f"/admin/auth/user/{self.ann.user_id}/password/").status_code, 404)

    def test_add_students_shows_password_once(self):
        response = self.client.post(self.url + "dodaj/", {"lista": "CD, 1\nEF, 2"})
        cards = response.context["cards"]
        self.assertEqual(len(cards), 2)
        self.assertIn("no-store", response["Cache-Control"])
        for student, password in cards:
            self.assertContains(response, password)
            self.assertTrue(student.user.check_password(password))
            self.assertNotContains(self.client.get(self.url + "postepy/"), password)
        self.assertContains(self.client.post(self.url + "dodaj/", {"lista": "CD, 1\nEF, 2"}), "już jest w tej klasie")
        self.assertEqual(Student.objects.count(), 4)
        log = str(list(LogEntry.objects.values_list("object_repr", "change_message")))
        self.assertNotIn(cards[0][1], log)
        self.assertNotIn(cards[0][0].user.username, log)

    def test_class_view_and_filters(self):
        self.add(self.ann)
        self.add(self.ann, "s1", "attempted")
        old = self.add(self.bob, "s2")
        ProgressEvent.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=40))
        rows = self.client.get(self.url + "postepy/").context["rows"]
        self.assertEqual([(s.pk, c[0]["done"], c[0]["attempts"]) for s, c in rows], [(self.ann.pk, 1, 2), (self.bob.pk, 1, 1)])
        since = (timezone.localdate() - timedelta(days=7)).isoformat()
        rows = self.client.get(self.url + "postepy/", {"od": since, "narzedzie": "sql-playground"}).context["rows"]
        self.assertEqual([c[0]["done"] for _, c in rows], [1, 0])
        self.assertEqual(self.client.get(self.url + "postepy/", {"od": "x"}).status_code, 200)

    def test_task_view(self):
        for student in (self.ann, self.bob):
            self.add(student, "s1")
            self.add(student, "s2", "attempted")
        self.add(self.ann, "s2")
        rows = self.client.get("/admin/students/schoolclass/zadania/", {"klasa": self.klass.pk}).context["rows"]
        self.assertEqual([(r["task_id"], r["percent"], r["per_student"]) for r in rows], [("s2", 50, 1.5), ("s1", 100, 1.0)])

    def test_csv_formulas(self):
        SchoolClass.objects.filter(pk=self.klass.pk).update(name="=1+1")
        self.add(self.ann, "-task")
        text = self.action("eksport", self.ann).content.decode()
        self.assertIn(";'=1+1;", text)
        self.assertIn(";'-task;", text)
        self.assertNotIn(self.bob.user.username, text)
        self.assertIn(self.ann.user.username, self.client.get(self.url + "postepy/?csv=1").content.decode())
        self.assertEqual(self.client.get("/admin/students/schoolclass/zadania/?csv=1").status_code, 200)
        self.assertEqual(self.client.get(f"/admin/students/student/{self.ann.pk}/historia/?csv=1").status_code, 200)

    def test_history(self):
        self.add(self.ann, "s1", score=1, max_score=1)
        response = self.client.get(f"/admin/students/student/{self.ann.pk}/historia/")
        self.assertContains(response, "Przeglądarka")

    def test_edit_keeps_login_and_results(self):
        self.add(self.ann)
        login = self.ann.user.username
        response = self.client.post(f"/admin/students/student/{self.ann.pk}/change/",
                                    {"initials": "AN", "number": 5, "school_class": self.klass.pk})
        self.assertEqual(response.status_code, 302)
        self.ann.refresh_from_db()
        self.assertEqual((self.ann.initials, self.ann.number, self.ann.user.username, self.ann.events.count()), ("AN", 5, login, 1))

    def test_move_class(self):
        self.add(self.ann)
        self.assertContains(self.action("przenies", self.ann, self.bob), "Klasa docelowa")
        self.assertEqual(self.klass.students.count(), 2)
        self.action("przenies", self.ann, self.bob, potwierdzam="tak", cel="4tpi")
        target = SchoolClass.objects.get(name="4tpi")
        self.assertEqual(target.students.count(), 2)
        self.assertEqual(self.ann.events.count(), 1)
        self.assertTrue(get_user_model().objects.get(pk=self.ann.user_id).check_password(self.ann_pw))

    def test_reset_needs_confirmation(self):
        self.action("hasla", self.ann)
        self.assertTrue(get_user_model().objects.get(pk=self.ann.user_id).check_password(self.ann_pw))
        self.ready(self.ann)
        [(student, password)] = self.action("hasla", self.ann, potwierdzam="tak").context["cards"]
        user = get_user_model().objects.get(pk=self.ann.user_id)
        self.assertTrue(user.check_password(password))
        self.assertTrue(user.student.must_change_password)

    def test_delete_is_confirmed_and_complete(self):
        self.add(self.ann)
        self.add(self.bob)
        self.action("usun", self.ann)
        self.assertEqual(Student.objects.count(), 2)
        self.action("usun", self.ann, potwierdzam="tak")
        self.assertFalse(get_user_model().objects.filter(pk=self.ann.user_id).exists())
        self.assertEqual(list(ProgressEvent.objects.values_list("student", flat=True)), [self.bob.pk])
        self.assertNotIn(self.ann.user.username, str(list(LogEntry.objects.values_list("object_repr", "change_message"))))

    def test_class_with_students_cannot_be_deleted_directly(self):
        self.assertEqual(self.client.post(self.url + "delete/", {"post": "yes"}).status_code, 403)
        self.action("usun", self.ann, self.bob, potwierdzam="tak")
        self.assertEqual(self.client.post(self.url + "delete/", {"post": "yes"}).status_code, 302)

    def test_student_from_other_class_is_ignored(self):
        other = SchoolClass.objects.create(name="1a")
        [(eve, _)] = accounts.create_students(other, [("EV", 1)])
        self.action("usun", eve, potwierdzam="tak")
        self.assertTrue(Student.objects.filter(pk=eve.pk).exists())
