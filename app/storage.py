import logging

from whitenoise.storage import CompressedManifestStaticFilesStorage

logger = logging.getLogger(__name__)


class StaticStorage(CompressedManifestStaticFilesStorage):
    """Jak whitenoise, ale ścieżka spoza manifestu nie wywala strony.

    jazzmin 3.0.5 w admin/base.html robi {% static 'vendor/bootswatch' %} (katalog, nie plik),
    czego nie ma w manifeście, więc cały panel admina zwracał 500.
    Pliki z manifestu nadal dostają nazwy z hashem; brakująca ścieżka idzie bez hasha (z ostrzeżeniem w logu).
    """

    def stored_name(self, name):
        try:
            return super().stored_name(name)
        except (ValueError, OSError):
            logger.warning("Brak w manifeście statyków: %s (podaję bez hasha)", name)
            return name
