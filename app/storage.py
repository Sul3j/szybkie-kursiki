import os

from whitenoise.storage import CompressedManifestStaticFilesStorage


class StaticStorage(CompressedManifestStaticFilesStorage):
    """Whitenoise + manifest, ale {% static %} dla katalogu nie wywala strony.

    jazzmin 3.0.5 w admin/base.html robi {% static 'vendor/bootswatch' %} (katalog, nie plik).
    Katalogów nie ma w manifeście, więc cały panel admina zwracał 500.
    Tylko dla katalogów zwracamy ścieżkę bez hasha; pozostałe przypadki działają jak dotąd.
    """

    def stored_name(self, name):
        try:
            return super().stored_name(name)
        except ValueError:
            if os.path.isdir(self.path(name)):
                return name
            raise
