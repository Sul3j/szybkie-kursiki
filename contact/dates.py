import calendar

from django.conf import settings
from django.utils import timezone


def months_ago(months, now=None):
    """Ta sama data i godzina `months` miesięcy wcześniej (31.08 minus 6 miesięcy = 28/29.02)."""
    now = now or timezone.now()
    index = now.year * 12 + now.month - 1 - months
    year, month = divmod(index, 12)
    month += 1
    return now.replace(year=year, month=month, day=min(now.day, calendar.monthrange(year, month)[1]))


def retention_cutoff(now=None):
    return months_ago(settings.CONTACT_RETENTION_MONTHS, now)
