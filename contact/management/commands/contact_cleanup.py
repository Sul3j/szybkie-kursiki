from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from contact.dates import retention_cutoff
from contact.models import ContactMessage
from contact.notifications import notify
from contact.ratelimit import purge_attempts


class Command(BaseCommand):
    help = "Usuwa zamknięte wiadomości po okresie przechowywania i ponawia nieudane powiadomienia."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Tylko pokaż numery wiadomości do usunięcia.")

    def handle(self, *args, dry_run=False, **options):
        expired = ContactMessage.objects.filter(
            status=ContactMessage.Status.CLOSED, closed_at__lte=retention_cutoff())
        if dry_run:
            numbers = ", ".join(str(pk) for pk in expired.order_by("pk").values_list("pk", flat=True))
            self.stdout.write(f"[dry-run] Do usunięcia: {numbers or 'nic'}. Niczego nie zmieniono.")
            return
        deleted, _ = expired.delete()
        purge_attempts()
        waiting = ContactMessage.objects.filter(
            status=ContactMessage.Status.NEW, notified_at=None, created_at__gte=timezone.now() - timedelta(days=7))
        sent = 0
        for message in waiting:
            if not notify(message):
                break  # poczta nadal nie działa, nie czekaj na limit czasu przy każdej wiadomości
            sent += 1
        self.stdout.write(f"Usunięto wiadomości: {deleted}. Ponowione powiadomienia: {sent}.")
