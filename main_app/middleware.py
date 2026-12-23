from django.conf import settings
from django.http import HttpResponsePermanentRedirect


class CanonicalHostMiddleware:
    """www.szybkie-kursiki.pl → szybkie-kursiki.pl (301), żeby w Google nie było dwóch kopii strony."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.META.get('HTTP_HOST', '').lower().startswith('www.') and request.method in ('GET', 'HEAD'):
            return HttpResponsePermanentRedirect(settings.SITE_URL + request.get_full_path())
        return self.get_response(request)
