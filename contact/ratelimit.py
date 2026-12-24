"""Limit wysyłek wspólny dla wszystkich procesów gunicorna (cache jest osobny w każdym z nich)."""
import ipaddress
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
from django.utils.crypto import salted_hmac

from .models import SendAttempt

WINDOW = timedelta(hours=1)


def client_ip(request):
    """X-Real-IP liczy się tylko wtedy, gdy połączenie przyszło od naszego proxy.

    Nginx hosta nadpisuje ten nagłówek adresem klienta. X-Forwarded-For pomijamy, bo jego
    początek ustala klient.
    """
    remote = _parse(request.META.get("REMOTE_ADDR"))
    if remote and any(remote in ipaddress.ip_network(net) for net in settings.CONTACT_TRUSTED_PROXIES):
        return _parse(request.META.get("HTTP_X_REAL_IP")) or remote
    return remote


def _parse(value):
    try:
        ip = ipaddress.ip_address((value or "").strip())
    except ValueError:
        return None
    return getattr(ip, "ipv4_mapped", None) or ip


def _key(request):
    ip = client_ip(request)
    if ip is not None and ip.version == 6:
        ip = ipaddress.ip_network(f"{ip}/64", strict=False)  # jedno łącze domowe ma całą sieć /64
    return salted_hmac("contact.ratelimit", str(ip), algorithm="sha256").hexdigest()


def purge_attempts():
    return SendAttempt.objects.filter(created_at__lte=timezone.now() - WINDOW).delete()[0]


def allow(request):
    """Zapisuje próbę i zwraca False, gdy przekroczono limit (najpierw zapis, więc bez wyścigu)."""
    purge_attempts()
    key = _key(request)
    attempt = SendAttempt.objects.create(key=key)
    if SendAttempt.objects.filter(key=key).count() > settings.CONTACT_RATE_LIMIT:
        attempt.delete()
        return False
    return True
