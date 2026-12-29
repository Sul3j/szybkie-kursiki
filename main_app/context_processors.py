from django.conf import settings


def site(request):
    """Adres kanoniczny zawsze w domenie głównej, niezależnie od nagłówka Host."""
    return {'SITE_URL': settings.SITE_URL, 'canonical_url': settings.SITE_URL + request.path,
            'student_accounts': settings.STUDENT_ACCOUNTS_ENABLED}
