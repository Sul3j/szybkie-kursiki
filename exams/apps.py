from django.apps import AppConfig


class ExamsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "exams"
    verbose_name = "Sprawdziany (zajęcia stacjonarne)"

    def ready(self):
        from . import signals  # noqa: F401
