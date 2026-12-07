"""Usuwanie plików z dysku razem z rekordami (FileField sam tego nie robi)."""
from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import Exam, Submission


def delete_file(field_file):
    if field_file and field_file.name:
        field_file.storage.delete(field_file.name)


@receiver(post_delete, sender=Submission)
def submission_deleted(sender, instance, **kwargs):
    delete_file(instance.file)


@receiver(post_delete, sender=Exam)
def exam_deleted(sender, instance, **kwargs):
    delete_file(instance.zip_file)
