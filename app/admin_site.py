"""Panel admina z drugim składnikiem logowania (TOTP)."""
from django import forms
from django.conf import settings
from django.contrib.admin import AdminSite
from django.contrib.admin.forms import AdminAuthenticationForm
from django_otp import match_token, user_has_device


class TwoFactorAuthenticationForm(AdminAuthenticationForm):
    otp_token = forms.CharField(label="Kod z aplikacji lub kod zapasowy", required=False, max_length=16)

    def clean(self):
        data = super().clean()  # najpierw hasło; bez niego nie zdradzamy, czy konto ma 2FA
        user = self.get_user()
        if user is None:
            return data
        if user_has_device(user):
            device = match_token(user, (self.cleaned_data.get("otp_token") or "").replace(" ", ""))
            if device is None:
                raise forms.ValidationError("Podaj aktualny kod z aplikacji (6 cyfr) albo kod zapasowy.", code="otp")
            user.otp_device = device  # django-otp oznacza sesję jako zweryfikowaną przy logowaniu
        elif settings.ADMIN_2FA_REQUIRED:
            raise forms.ValidationError(
                "To konto nie ma włączonego 2FA. Włącz je na serwerze poleceniem admin_2fa.", code="otp")
        return data


class KursikiAdminSite(AdminSite):
    login_form = TwoFactorAuthenticationForm

    def has_permission(self, request):
        if not super().has_permission(request):
            return False
        if request.user.is_verified():
            return True
        return not settings.ADMIN_2FA_REQUIRED and not user_has_device(request.user)

    def login(self, request, extra_context=None):
        response = super().login(request, extra_context)
        if request.method == "POST" and response.status_code == 302 and request.user.is_authenticated:
            request.session.set_expiry(settings.ADMIN_SESSION_AGE)
        return response

    def each_context(self, request):
        context = super().each_context(request)
        if context["has_permission"] and request.user.has_perm("contact.view_contactmessage"):
            from contact.admin import stale_messages
            from contact.models import ContactMessage
            context["contact_new_count"] = ContactMessage.objects.filter(status=ContactMessage.Status.NEW).count()
            context["contact_stale_count"] = stale_messages().count()
        context["students_need_2fa"] = context["has_permission"] and not request.user.is_verified()
        return context
