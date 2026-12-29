from django import forms

from .models import BODY_MAX_LENGTH, ContactMessage


class BodyField(forms.CharField):
    def to_python(self, value):
        # Przeglądarka liczy nowy wiersz jako 1 znak, a wysyła 2 (CRLF)
        return super().to_python(value.replace("\r\n", "\n") if isinstance(value, str) else value)


class ContactForm(forms.ModelForm):
    topic = forms.ChoiceField(
        label="Czego dotyczy wiadomość?", choices=ContactMessage.Topic.choices, widget=forms.RadioSelect,
        error_messages={"required": "Wybierz temat wiadomości.", "invalid_choice": "Wybierz temat wiadomości."},
    )
    body = BodyField(
        label="Treść", max_length=BODY_MAX_LENGTH, widget=forms.Textarea(attrs={"rows": 8}),
        help_text="Nie podawaj danych wrażliwych (np. o zdrowiu), haseł ani danych innych osób.",
        error_messages={
            "required": "Napisz treść wiadomości.",
            "max_length": "Wiadomość jest za długa: ma %(show_value)d znaków, a może mieć najwyżej %(limit_value)d.",
        },
    )
    email = forms.EmailField(
        label="E-mail (opcjonalnie)", required=False, max_length=254, help_text="Podaj tylko, jeśli chcesz odpowiedź.",
        widget=forms.EmailInput(attrs={"autocomplete": "email"}),
        error_messages={"invalid": "Popraw adres e-mail, np. nazwa@example.com, albo zostaw to pole puste."},
    )
    # Pułapka na boty: pole niewidoczne dla ludzi. Nazwa nie może pasować do autouzupełniania.
    dodatkowe = forms.CharField(
        label="Zostaw to pole puste", required=False,
        widget=forms.TextInput(attrs={"autocomplete": "off", "tabindex": "-1"}),
    )

    class Meta:
        model = ContactMessage
        fields = ["topic", "body", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, use_required_attribute=False, **kwargs)
        for name in ("body", "email"):  # atrybuty tematu są na grupie przycisków w _form.html
            field = self.fields[name]
            attrs = field.widget.attrs
            if field.required:
                attrs["aria-required"] = "true"
            described = [f"id_{name}_help"] if field.help_text else []
            if name == "body":
                described.append("id_body_count")
            if self.is_bound and self.errors.get(name):
                attrs["aria-invalid"] = "true"
                described.insert(0, f"id_{name}_error")
            if described:
                attrs["aria-describedby"] = " ".join(described)

    @property
    def is_spam(self):
        return bool(self.data.get("dodatkowe"))
