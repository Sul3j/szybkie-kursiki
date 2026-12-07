import hashlib
import os
import uuid

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.files.storage import FileSystemStorage
from django.core.validators import FileExtensionValidator, MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class PrivateStorage(FileSystemStorage):
    """Pliki poza MEDIA_ROOT: nie są serwowane przez nginx, wydaje je tylko Django.

    Katalog czytany z settings przy każdym użyciu, żeby testy mogły go podmienić.
    Brak base_url: storage.url() rzuca wyjątek, więc żaden plik nie dostanie publicznego adresu.
    """

    base_url = None

    @property
    def base_location(self):
        return str(settings.PRIVATE_MEDIA_ROOT)

    @property
    def location(self):
        return os.path.abspath(self.base_location)


private_storage = PrivateStorage()


def exam_zip_path(instance, filename):
    return f"sprawdziany/aplikacje/{uuid.uuid4().hex}.zip"


def submission_path(instance, filename):
    return f"sprawdziany/prace/{instance.exam_id}/slot_{instance.slot:02d}_{uuid.uuid4().hex[:12]}.pdf"


class Exam(models.Model):
    title = models.CharField("Tytuł", max_length=200)
    slug = models.SlugField("Slug (adres)", max_length=200, unique=True)
    description = models.TextField(
        "Instrukcja dla uczniów", blank=True,
        help_text="Widoczna dopiero po podaniu hasła. Zwykły tekst, nowe linie są zachowane.",
    )
    zip_file = models.FileField(
        "Aplikacja (ZIP)", upload_to=exam_zip_path, storage=private_storage, max_length=255,
        validators=[FileExtensionValidator(["zip"])],
    )
    zip_original_name = models.CharField("Nazwa pliku ZIP", max_length=255, blank=True, editable=False)
    password_hash = models.CharField(max_length=128, editable=False)
    slot_count = models.PositiveSmallIntegerField(
        "Liczba slotów", default=16, validators=[MinValueValidator(1), MaxValueValidator(60)],
        help_text="Numery z dziennika, od 1 do tej liczby.",
    )
    is_active = models.BooleanField("Widoczny dla uczniów", default=True)
    submissions_open = models.BooleanField(
        "Przyjmowanie prac otwarte", default=True,
        help_text="Odznacz po zakończeniu sprawdzianu, żeby uczniowie nie mogli już nic oddać.",
    )
    created_at = models.DateTimeField("Utworzono", auto_now_add=True)
    updated_at = models.DateTimeField("Zmieniono", auto_now=True)

    class Meta:
        verbose_name = "Sprawdzian"
        verbose_name_plural = "Sprawdziany"
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("exams:detail", args=[self.slug])

    def set_password(self, raw_password):
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password):
        return bool(self.password_hash) and check_password(raw_password, self.password_hash)

    @property
    def access_token(self):
        """Wartość trzymana w sesji ucznia. Zmiana hasła zmienia token, więc stare sesje tracą dostęp."""
        return hashlib.sha256(f"{self.pk}:{self.password_hash}".encode()).hexdigest()

    @property
    def slots(self):
        return range(1, self.slot_count + 1)


class Submission(models.Model):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="submissions", verbose_name="Sprawdzian")
    slot = models.PositiveSmallIntegerField("Numer w dzienniku")
    file = models.FileField("Raport (PDF)", upload_to=submission_path, storage=private_storage, max_length=255)
    original_name = models.CharField("Nazwa pliku od ucznia", max_length=255)
    size = models.PositiveIntegerField("Rozmiar (B)", default=0)
    uploaded_at = models.DateTimeField("Oddano", auto_now=True)
    ip_address = models.GenericIPAddressField("Adres IP", null=True, blank=True)

    class Meta:
        verbose_name = "Oddana praca"
        verbose_name_plural = "Oddane prace"
        ordering = ["exam", "slot"]
        constraints = [
            models.UniqueConstraint(fields=["exam", "slot"], name="exams_unique_slot_per_exam"),
        ]

    def __str__(self):
        return f"{self.exam} – nr {self.slot}"

    @property
    def download_name(self):
        return f"nr_{self.slot:02d}.pdf"
