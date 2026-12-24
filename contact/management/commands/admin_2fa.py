import qrcode
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django_otp.plugins.otp_static.models import StaticDevice, StaticToken
from django_otp.plugins.otp_totp.models import TOTPDevice

CODES = 10


class Command(BaseCommand):
    help = "Włącza 2FA dla konta panelu: kod QR, potwierdzenie i kody zapasowe. Uruchom z docker exec -it."

    def add_arguments(self, parser):
        parser.add_argument("username")
        parser.add_argument("--wylacz", action="store_true", help="Usuń 2FA z konta (np. po utracie telefonu).")

    def handle(self, *args, username, wylacz=False, **options):
        user = get_user_model().objects.filter(username=username, is_staff=True).first()
        if user is None:
            raise CommandError("Nie ma takiego konta z dostępem do panelu.")
        if wylacz:
            self._remove(user)
            self.stdout.write("2FA wyłączone.")
            return

        device = TOTPDevice.objects.create(user=user, name="Telefon", confirmed=False)  # nieaktywne do potwierdzenia
        try:
            self._confirm(device)
        except BaseException:
            device.delete()
            raise

        with transaction.atomic():
            TOTPDevice.objects.filter(user=user).exclude(pk=device.pk).delete()
            StaticDevice.objects.filter(user=user).delete()
            device.confirmed = True
            device.save()
            backup = StaticDevice.objects.create(user=user, name="Kody zapasowe")
            tokens = [StaticToken.random_token() for _ in range(CODES)]
            StaticToken.objects.bulk_create(StaticToken(device=backup, token=t) for t in tokens)
        self.stdout.write("2FA włączone. Kody zapasowe (jednorazowe), zapisz je w menedżerze haseł:")
        for token in tokens:
            self.stdout.write(f"  {token}")

    def _confirm(self, device):
        qr = qrcode.QRCode()
        qr.add_data(device.config_url)
        qr.print_ascii(out=self.stdout, invert=True)
        self.stdout.write("Zeskanuj kod w aplikacji uwierzytelniającej.")
        for _ in range(3):
            if device.verify_token(input("Kod z aplikacji: ").strip()):
                return
            device.throttle_reset()  # tu nie zgaduje nikt obcy, więc bez czekania po pomyłce
            self.stdout.write("Kod nie pasuje.")
        raise CommandError("Nie potwierdzono kodu. Nic nie zmieniono.")

    @staticmethod
    def _remove(user):
        TOTPDevice.objects.filter(user=user).delete()
        StaticDevice.objects.filter(user=user).delete()
