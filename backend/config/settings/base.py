from datetime import timedelta
import logging
from pathlib import Path
import re

from django.core.exceptions import ImproperlyConfigured
import environ

BASE_DIR = Path(__file__).resolve().parent.parent.parent
ROOT_DIR = BASE_DIR.parent

env = environ.Env(
    DJANGO_DEBUG=(bool, False),
    DJANGO_ALLOWED_HOSTS=(list, ["localhost", "127.0.0.1"]),
    CORS_ALLOWED_ORIGINS=(list, ["http://localhost:5174", "http://127.0.0.1:5174"]),
    CSRF_TRUSTED_ORIGINS=(list, ["http://localhost:5174", "http://127.0.0.1:5174"]),
    JWT_REFRESH_COOKIE_SECURE=(bool, False),
    JWT_REFRESH_COOKIE_SAMESITE=(str, "Lax"),
)

env_file = ROOT_DIR / ".env"
if env_file.exists():
    environ.Env.read_env(env_file)

DEV_INSECURE_SECRET_KEY = "insecure-social-dev-key-change-me"
SECRET_KEY = env("DJANGO_SECRET_KEY", default=DEV_INSECURE_SECRET_KEY)
DEBUG = env("DJANGO_DEBUG")
ALLOWED_HOSTS = env("DJANGO_ALLOWED_HOSTS")

INSTALLED_APPS = [
    "daphne",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third-party
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "corsheaders",
    "drf_spectacular",
    "channels",
    # Local apps
    "apps.common",
    "apps.accounts",
    "apps.profiles",
    "apps.friendships",
    "apps.posts",
    "apps.comments",
    "apps.reactions",
    "apps.feeds",
    "apps.notifications",
    "apps.messaging",
    "apps.search",
]

AUTH_USER_MODEL = "accounts.User"

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": {
        "ENGINE": env("DB_ENGINE", default="django.db.backends.postgresql"),
        "NAME": env("DB_NAME", default="social_media_db"),
        "USER": env("DB_USER", default="social_user"),
        "PASSWORD": env("DB_PASSWORD", default="social_dev_password"),
        "HOST": env("DB_HOST", default="127.0.0.1"),
        "PORT": env("DB_PORT", default="5432"),
    }
}

REDIS_URL = env("REDIS_URL", default="").strip()
if REDIS_URL:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels_redis.core.RedisChannelLayer",
            "CONFIG": {
                "hosts": [REDIS_URL],
            },
        }
    }
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
else:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer",
        }
    }
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "pulsecircle-default",
        }
    }

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"
PULSE_ASSIGN_DEFAULT_AVATARS = True

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

CORS_ALLOWED_ORIGINS = env("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = env("CSRF_TRUSTED_ORIGINS")

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "config.pagination.StandardPagePagination",
    "PAGE_SIZE": 20,
    "DEFAULT_THROTTLE_RATES": {
        "auth": "20/min",
        "write": "60/min",
        "search": "40/min",
        "messages": "60/min",
    },
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=15),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

PASSWORD_RESET_TIMEOUT = 3600
SESSION_COOKIE_HTTPONLY = True
DATA_UPLOAD_MAX_MEMORY_SIZE = 26 * 1024 * 1024

JWT_REFRESH_COOKIE_NAME = "refresh_token"
JWT_REFRESH_COOKIE_PATH = "/api/v1/auth/"
JWT_REFRESH_COOKIE_SECURE = env("JWT_REFRESH_COOKIE_SECURE")
JWT_REFRESH_COOKIE_SAMESITE = env("JWT_REFRESH_COOKIE_SAMESITE")

DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="noreply@pulsecircle.local")
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)
REQUIRE_EMAIL_VERIFICATION = env.bool("REQUIRE_EMAIL_VERIFICATION", default=False)
FRONTEND_BASE_URL = env("FRONTEND_BASE_URL", default="http://localhost:5174")

SPECTACULAR_SETTINGS = {
    "TITLE": "PulseCircle Social Media API",
    "DESCRIPTION": "Versioned REST + WebSocket API for PulseCircle social networking platform.",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "ENUM_NAME_OVERRIDES": {
        "ContentReportStatusEnum": [
            ("open", "Open"),
            ("reviewed", "Reviewed"),
            ("resolved", "Resolved"),
            ("dismissed", "Dismissed"),
        ],
        "FriendRequestStatusEnum": [
            ("pending", "Pending"),
            ("accepted", "Accepted"),
            ("rejected", "Rejected"),
            ("cancelled", "Cancelled"),
        ],
        "PostStatusEnum": [
            ("active", "Active"),
            ("hidden", "Hidden"),
            ("deleted", "Deleted"),
        ],
        "AudienceEnum": [
            ("public", "Public"),
            ("friends", "Friends"),
            ("private", "Private"),
        ],
    },
}

class RedactSecretsFilter(logging.Filter):
    """Mask Bearer JWTs and WebSocket tickets if ever emitted into application logs."""

    _BEARER_RE = re.compile(r"(Bearer\s+)[A-Za-z0-9\-_\.]+", re.IGNORECASE)
    _TICKET_RE = re.compile(r"(ticket\.)[A-Za-z0-9\-_]+")

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            msg = self._BEARER_RE.sub(r"\1[REDACTED]", record.msg)
            record.msg = self._TICKET_RE.sub(r"\1[REDACTED]", msg)
        return True


LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "redact_secrets": {
            "()": "config.settings.base.RedactSecretsFilter",
        },
    },
    "formatters": {
        "standard": {"format": "[%(asctime)s] %(levelname)s %(name)s: %(message)s"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "standard",
            "filters": ["redact_secrets"],
        },
    },
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
        "channels": {"handlers": ["console"], "level": "INFO", "propagate": False},
        "apps": {"handlers": ["console"], "level": "INFO", "propagate": False},
    },
    "root": {"handlers": ["console"], "level": "INFO"},
}


def validate_production_settings(secret_key: str, db_config: dict, allowed_hosts: list[str] | None = None) -> None:
    """Fail fast if production deploys with missing, short, or placeholder credentials."""
    normalized = (secret_key or "").strip()
    disallowed_keys = {
        "",
        DEV_INSECURE_SECRET_KEY,
        "local-dev-secret-key-social-media-platform-2026",
        "replace-with-local-dev-secret-key",
        "build-only-placeholder",
        "change-me",
    }
    if normalized in disallowed_keys or "change-me" in normalized.lower() or len(normalized) < 32:
        raise ImproperlyConfigured("DJANGO_SECRET_KEY must be a unique >=32-char secret in production.")
    for field in ("NAME", "USER", "PASSWORD", "HOST"):
        if not str(db_config.get(field, "")).strip():
            raise ImproperlyConfigured(f"Database field '{field}' must be set cleanly in production.")
    disallowed_passwords = {"social_dev_password", "change-me", "postgres", "password", "admin"}
    if str(db_config.get("PASSWORD", "")).strip() in disallowed_passwords:
        raise ImproperlyConfigured("DB_PASSWORD must not use default or placeholder credentials in production.")
    if allowed_hosts and "*" in allowed_hosts:
        raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must not contain wildcard '*' in production.")
