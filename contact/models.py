from django.db import models
from django.utils import timezone

BODY_MAX_LENGTH = 3000


class ContactMessage(models.Model):
    class Topic(models.TextChoices):
        ERROR = "blad", "Błąd w lekcji"
        QUESTION = "pytanie", "Pytanie"
        SUGGESTION = "propozycja", "Propozycja"
        OTHER = "inne", "Inne"

    class Status(models.TextChoices):
        NEW = "nowa", "Nowa"
        IN_PROGRESS = "w_toku", "W toku"
        CLOSED = "zamknieta", "Zamknięta"

    created_at = models.DateTimeField("Data", default=timezone.now, editable=False, db_index=True)
    topic = models.CharField("Temat", max_length=20, choices=Topic.choices)
    body = models.TextField("Treść", max_length=BODY_MAX_LENGTH)
    email = models.EmailField("E-mail", blank=True, db_index=True)
    page_path = models.CharField("Strona", max_length=300, blank=True)
    status = models.CharField("Status", max_length=20, choices=Status.choices, default=Status.NEW, db_index=True)
    closed_at = models.DateTimeField("Data zamknięcia", null=True, blank=True, editable=False, db_index=True)
    note = models.TextField("Notatka wewnętrzna", blank=True)
    notified_at = models.DateTimeField("Powiadomienie wysłane", null=True, blank=True, editable=False)

    class Meta:
        verbose_name = "Wiadomość"
        verbose_name_plural = "Wiadomości"
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        # Trafia do dziennika zmian panelu, który zostaje po usunięciu wiadomości:
        # nie dodawaj tu treści ani adresu e-mail.
        return f"Wiadomość nr {self.pk}"

    def save(self, *args, **kwargs):
        if self.status == self.Status.CLOSED:
            self.closed_at = self.closed_at or timezone.now()
        else:
            self.closed_at = None
        fields = kwargs.get("update_fields")
        if fields is not None and "status" in fields:
            kwargs["update_fields"] = {*fields, "closed_at"}
        super().save(*args, **kwargs)


class SendAttempt(models.Model):
    """Ślad wysyłki do limitu: HMAC z IP, bez żadnego powiązania z wiadomością. Ważny godzinę."""

    key = models.CharField(max_length=64)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        indexes = [models.Index(fields=["key", "created_at"], name="contact_attempt_key_idx")]
