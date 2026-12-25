from django import forms
from django.contrib.auth import password_validation


class LoginForm(forms.Form):
    login = forms.CharField(label="Login", max_length=150, error_messages={"required": "Wpisz login z karteczki."},
                            widget=forms.TextInput(attrs={"autocomplete": "username", "autocapitalize": "none", "spellcheck": "false"}))
    password = forms.CharField(label="Hasło", strip=False, max_length=200, error_messages={"required": "Wpisz hasło."},
                               widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, use_required_attribute=False, **kwargs)

    def clean_login(self):
        return self.cleaned_data["login"].strip().lower()


class PasswordForm(forms.Form):
    current = forms.CharField(label="Obecne hasło", strip=False, max_length=200,
                              widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))
    new = forms.CharField(label="Nowe hasło", strip=False, max_length=200,
                          help_text="Co najmniej 8 znaków, nie same cyfry i nie coś łatwego do zgadnięcia.",
                          widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))
    repeat = forms.CharField(label="Powtórz nowe hasło", strip=False, max_length=200,
                             widget=forms.PasswordInput(attrs={"autocomplete": "new-password"}))

    def __init__(self, user, *args, first=False, **kwargs):
        super().__init__(*args, use_required_attribute=False, **kwargs)
        self.user = user
        for field in self.fields.values():
            field.error_messages["required"] = "Uzupełnij to pole."
        if first:  # uczeń przed chwilą zalogował się hasłem startowym
            del self.fields["current"]

    def clean_current(self):
        if not self.user.check_password(self.cleaned_data["current"]):
            raise forms.ValidationError("Obecne hasło jest niepoprawne.")
        return self.cleaned_data["current"]

    def clean_new(self):
        new = self.cleaned_data["new"]
        password_validation.validate_password(new, self.user)
        if self.user.check_password(new):
            raise forms.ValidationError("Wybierz inne hasło niż dotychczasowe.")
        return new

    def clean(self):
        data = super().clean()
        if data.get("new") and data.get("repeat") and data["new"] != data["repeat"]:
            self.add_error("repeat", "Hasła nie są takie same.")
        return data
