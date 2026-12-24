import logging
import smtplib

from django.conf import settings
from django.core.mail import EmailMessage
from django.urls import reverse
from django.utils import timezone

from .models import ContactMessage

logger = logging.getLogger(__name__)


def notify(message):
    """Powiadomienie bez treści i adresu nadawcy. Zwraca False, gdy się nie udało; wiadomość jest już w bazie."""
    if not settings.CONTACT_NOTIFY_EMAIL or not settings.EMAIL_HOST:
        logger.warning("Kontakt: poczta nie jest skonfigurowana, powiadomienie nr %s czeka", message.pk)
        return False
    link = settings.SITE_URL + reverse("admin:contact_contactmessage_change", args=[message.pk])
    try:
        EmailMessage(
            subject=f"Nowa wiadomość: {message.get_topic_display()}",
            body=f"Temat: {message.get_topic_display()}\nPanel: {link}\n",
            to=[settings.CONTACT_NOTIFY_EMAIL],
        ).send()
    except (OSError, smtplib.SMTPException, ValueError) as error:
        # sam typ błędu: komunikat serwera poczty może zawierać adresy
        logger.error("Kontakt: nie wysłano powiadomienia nr %s (%s)", message.pk, type(error).__name__)
        return False
    ContactMessage.objects.filter(pk=message.pk).update(notified_at=timezone.now())
    return True
