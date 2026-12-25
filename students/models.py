from django.conf import settings
from django.db import models
from django.utils import timezone


class SchoolClass(models.Model):
    name = models.CharField("Klasa", max_length=30, unique=True, help_text="Np. 3tpi. Zmiana nazwy nie zmienia loginów ani wyników.")
    created_at = models.DateTimeField("Utworzono", default=timezone.now, editable=False)

    class Meta:
        verbose_name = "Klasa"
        verbose_name_plural = "Klasy"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Student(models.Model):
    """Dane ucznia widoczne tylko w panelu. Login i hash hasła są w zwykłym koncie Django (bez dostępu do panelu)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student", verbose_name="Login")
    school_class = models.ForeignKey(SchoolClass, on_delete=models.PROTECT, related_name="students", verbose_name="Klasa")
    initials = models.CharField("Inicjały", max_length=6)
    number = models.PositiveSmallIntegerField("Numer w dzienniku")
    must_change_password = models.BooleanField("Hasło startowe", default=True, editable=False)
    last_activity = models.DateTimeField("Ostatnia aktywność", null=True, blank=True, editable=False)
    created_at = models.DateTimeField("Utworzono", default=timezone.now, editable=False)

    class Meta:
        verbose_name = "Uczeń"
        verbose_name_plural = "Uczniowie"
        ordering = ["school_class__name", "number", "pk"]

    def __str__(self):
        # Trafia do dziennika zmian panelu, który zostaje po usunięciu ucznia: bez inicjałów i loginu.
        return f"Uczeń nr {self.pk}"


class ProgressEvent(models.Model):
    class Status(models.TextChoices):
        ATTEMPTED = "attempted", "Podejście"
        COMPLETED = "completed", "Ukończone"

    class Source(models.TextChoices):
        SERVER = "server", "Serwer"
        BROWSER = "browser", "Przeglądarka"
        SELF = "self", "Odhaczone przez ucznia"

    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="events", verbose_name="Uczeń")
    event_id = models.UUIDField("Id zdarzenia")
    tool = models.CharField("Narzędzie", max_length=40)
    task_id = models.CharField("Zadanie", max_length=100)
    status = models.CharField("Status", max_length=10, choices=Status.choices)
    score = models.FloatField("Wynik", null=True)
    max_score = models.FloatField("Maks.", null=True)
    schema_version = models.PositiveSmallIntegerField("Wersja schematu")
    source = models.CharField("Kto sprawdził", max_length=10, choices=Source.choices, default=Source.BROWSER)
    imported = models.BooleanField("Dołączone z przeglądarki", default=False)
    created_at = models.DateTimeField("Czas", default=timezone.now, editable=False)

    class Meta:
        verbose_name = "Zdarzenie"
        verbose_name_plural = "Zdarzenia"
        ordering = ["-created_at", "-pk"]
        constraints = [models.UniqueConstraint(fields=["student", "event_id"], name="students_event_once")]
        indexes = [
            models.Index(fields=["student", "tool", "task_id"], name="students_event_task_idx"),
            models.Index(fields=["tool", "created_at"], name="students_event_time_idx"),
        ]

    def __str__(self):
        return f"Zdarzenie nr {self.pk}"


class LoginFailure(models.Model):
    """Nieudana próba logowania: HMAC-i zamiast loginu i adresu IP. Usuwane po 15 minutach."""

    pair_key = models.CharField(max_length=64, db_index=True)
    login_key = models.CharField(max_length=64, db_index=True)
    ip_key = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)
