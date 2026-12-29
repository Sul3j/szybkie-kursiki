import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("DJANGO_SECRET_KEY")
DEBUG = os.getenv("DJANGO_DEBUG", "0") not in ("0", "false", "False")

allowed_hosts_raw = os.getenv("DJANGO_ALLOWED_HOSTS", "")
# Adres kanoniczny (canonical, dane strukturalne, przekierowanie z www)
SITE_URL = os.getenv("SITE_URL", "https://szybkie-kursiki.pl").rstrip("/")

ALLOWED_HOSTS = [h.strip() for h in allowed_hosts_raw.split(",") if h.strip()] or ["*"]

INSTALLED_APPS = [
    'contact',  # przed jazzmin: rozszerza jego stronę główną panelu i logowanie
    'jazzmin',
    'app.admin_config.KursikiAdminConfig',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sitemaps',
    'main_app',
    'exams',
    'students',
    'ckeditor',
    'django_otp',
    'django_otp.plugins.otp_totp',
    'django_otp.plugins.otp_static',
]

MIDDLEWARE = [
    'main_app.middleware.CanonicalHostMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # Serve static files
    'django.middleware.gzip.GZipMiddleware',  # Compress responses
    'django.middleware.http.ConditionalGetMiddleware',  # ETag / 304 dla niezmienionych stron
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django_otp.middleware.OTPMiddleware',
    'students.sessions.StudentSessionMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = "app.urls"

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'main_app' / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'main_app.context_processors.site',
            ],
            'builtins': [
                'main_app.templatetags.custom_filters',
            ],
        },
    }
]

WSGI_APPLICATION = "app.wsgi.application"


# Database (MySQL)
import sys

# Use SQLite for tests (faster and doesn't require database creation permissions)
if 'test' in sys.argv:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "HOST": os.getenv("MYSQL_HOST", "db"),
            "PORT": int(os.getenv("MYSQL_PORT", "3306")),
            "NAME": os.getenv("MYSQL_DATABASE", "mydatabase"),
            "USER": os.getenv("MYSQL_USER", "myuser"),
            "PASSWORD": os.getenv("MYSQL_PASSWORD", "mypassword"),
            "OPTIONS": {
                "charset": "utf8mb4",
                "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
            },
            "CONN_MAX_AGE": 600,  # Connection pooling - keep connections open for 10 min
        }
    }

# Cache Configuration
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
        'OPTIONS': {
            'MAX_ENTRIES': 1000
        }
    }
}

# Session optimization
# Tylko baza: LocMemCache jest osobny w każdym procesie gunicorna, więc z cached_db wylogowana sesja
# działałaby dalej w pozostałych procesach.
SESSION_ENGINE = 'django.contrib.sessions.backends.db'

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "pl"

TIME_ZONE = "Europe/Warsaw"

USE_I18N = True

USE_TZ = True

LANGUAGES = [
    ("pl", "Polski"),
    ("en", "English"),
]

LOCALE_PATHS = [BASE_DIR / "locale"]

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"
STATIC_ROOT = BASE_DIR / "staticfiles"

# Pliki prywatne (sprawdziany i prace uczniów): poza MEDIA_ROOT, nginx ich nie serwuje,
# wydaje je tylko Django po sprawdzeniu hasła lub uprawnień admina.
PRIVATE_MEDIA_ROOT = BASE_DIR / "private_media"
EXAM_PDF_MAX_SIZE = 25 * 1024 * 1024  # maks. rozmiar raportu PDF ucznia

# --- Formularz kontaktowy ---
CONTACT_NOTIFY_EMAIL = os.getenv("CONTACT_NOTIFY_EMAIL", "kontakt@szybkie-kursiki.pl")
CONTACT_RETENTION_MONTHS = 6  # od zamknięcia sprawy; liczba jest też w polityce prywatności i regulaminie
CONTACT_RATE_LIMIT = 10  # wiadomości na godzinę z jednego IP (cała klasa ma zwykle jeden adres)
# Adres usługodawcy w regulaminie (art. 5 ust. 2 ustawy o świadczeniu usług drogą elektroniczną); repo jest publiczne
CONTACT_PROVIDER_ADDRESS = os.getenv("CONTACT_PROVIDER_ADDRESS", "")
# Gunicorn przyjmuje połączenia tylko z hosta (127.0.0.1:8000) i sieci Dockera; tylko tym adresom wierzymy w X-Real-IP
CONTACT_TRUSTED_PROXIES = ["127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"]

# --- Poczta (powiadomienia). Bez EMAIL_HOST wiadomości zapisują się w panelu, a powiadomienia czekają ---
EMAIL_HOST = os.getenv("EMAIL_HOST", "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT") or 587)
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_SSL = EMAIL_PORT == 465
EMAIL_USE_TLS = not EMAIL_USE_SSL
EMAIL_TIMEOUT = 5
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL") or "kontakt@szybkie-kursiki.pl"

# --- Panel: drugi składnik (TOTP) ---
# Włącz dopiero po `manage.py admin_2fa <login>`. Konto z włączonym 2FA zawsze musi podać kod.
ADMIN_2FA_REQUIRED = os.getenv("ADMIN_2FA_REQUIRED", "0") in ("1", "true", "True")
ADMIN_SESSION_AGE = 12 * 3600
OTP_TOTP_ISSUER = "Szybkie Kursiki"
OTP_ADMIN_HIDE_SENSITIVE_DATA = True

# --- Konta uczniów i postępy z narzędzi ---
# Wyłączone: uczniowie nie widzą kont (/konto/ daje 404, API nie działa, narzędzia chowają przycisk logowania).
# Panel nauczyciela i dane w bazie zostają bez zmian.
STUDENT_ACCOUNTS_ENABLED = os.getenv("STUDENT_ACCOUNTS_ENABLED", "0") in ("1", "true", "True")
# Tylko podłączone narzędzia: ta lista jest jednocześnie listą CORS i dozwolonych adresów powrotu po logowaniu.
# Narzędzie, w którym kod ucznia działa z uprawnieniami strony, dopisz dopiero po jego odizolowaniu.
# Lokalnie można nadpisać: STUDENT_TOOL_ORIGINS="sql-playground=http://localhost:3002"
STUDENT_TOOL_ORIGINS = dict(
    pair.split("=", 1) for pair in
    (os.getenv("STUDENT_TOOL_ORIGINS") or "sql-playground=https://sql-playground.szybkie-kursiki.pl,"
     "algorithm-lab=https://algorithm-lab.szybkie-kursiki.pl,"
     "web-dev-academy=https://web-dev-academy.szybkie-kursiki.pl,"
     "net-lab=https://net-lab.szybkie-kursiki.pl,"
     "byte-war=https://byte-war.szybkie-kursiki.pl,"
     "code-lab=https://code-lab.szybkie-kursiki.pl,"
     "web-academy=https://web-academy.szybkie-kursiki.pl").split(",")
)
STUDENT_IDLE_SECONDS = 2 * 3600
STUDENT_EVENTS_PER_DAY = 3000  # na ucznia

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

MARKDOWN_EXTENSIONS = [
    'markdown.extensions.extra',
    'markdown.extensions.codehilite',
    'markdown.extensions.fenced_code',
    'markdown.extensions.tables',
    'markdown.extensions.toc'
]

PYGMENTS_STYLE = 'monokai'

JAZZMIN_SETTINGS = {
    "site_title": "Szybkie Kursiki Admin",
    "site_header": "Szybkie Kursiki",
    "site_brand": "Panel Administracyjny",
    "site_logo": None,
    "welcome_sign": "Witaj w panelu administracyjnym Szybkie Kursiki",
    "copyright": "Szybkie Kursiki",
    "search_model": ["main_app.Course", "main_app.Lesson"],
    "user_avatar": None,

    "topmenu_links": [
        {"name": "Strona główna", "url": "/", "new_window": True},
        {"name": "Pomoc", "url": "https://github.com/farridav/django-jazzmin/issues", "new_window": True},
    ],

    "show_sidebar": True,
    "navigation_expanded": True,
    "hide_apps": [],
    "hide_models": [],
    "order_with_respect_to": ["main_app", "auth"],

    "icons": {
        "auth": "fas fa-users-cog",
        "auth.user": "fas fa-user",
        "auth.Group": "fas fa-users",
        "main_app.Course": "fas fa-graduation-cap",
        "main_app.Lesson": "fas fa-book-open",
        "main_app.Quiz": "fas fa-question-circle",
        "main_app.Question": "fas fa-question",
        "main_app.Answer": "fas fa-check-circle",
        "main_app.PracticalTask": "fas fa-code",
        "main_app.Tag": "fas fa-tags",
        "main_app.BlogPost": "fas fa-blog",
        "main_app.VideoPlaylist": "fas fa-video",
        "exams.Exam": "fas fa-file-signature",
        "exams.Submission": "fas fa-file-pdf",
        "contact.ContactMessage": "fas fa-envelope",
        "students.SchoolClass": "fas fa-users",
        "students.Student": "fas fa-user",
    },

    "default_icon_parents": "fas fa-chevron-circle-right",
    "default_icon_children": "fas fa-circle",

    "related_modal_active": False,

    "custom_css": None,
    "custom_js": None,
    "use_google_fonts_cdn": True,
    "show_ui_builder": False,

    "changeform_format": "horizontal_tabs",
    "changeform_format_overrides": {
        "auth.user": "collapsible",
        "auth.group": "vertical_tabs"
    },
}

# Performance optimizations
if not DEBUG:
    # Proxy SSL header - trust X-Forwarded-Proto from nginx
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

    # Security settings for production
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    # __Host-: przeglądarka odrzuci ciasteczko z atrybutem Domain, więc subdomena nie podstawi cudzej sesji
    SESSION_COOKIE_NAME = '__Host-sessionid'
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'

    # HSTS settings
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True

# Template caching in production
if not DEBUG:
    TEMPLATES[0]['OPTIONS']['loaders'] = [
        ('django.template.loaders.cached.Loader', [
            'django.template.loaders.filesystem.Loader',
            'django.template.loaders.app_directories.Loader',
        ]),
    ]
    # Remove APP_DIRS when using cached loader
    TEMPLATES[0]['APP_DIRS'] = False

# WhiteNoise configuration for static files
STORAGES = {
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "app.storage.StaticStorage",
    },
}