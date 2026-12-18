from .base import *  # noqa: F401, F403

DEBUG = False
PULSE_ASSIGN_DEFAULT_AVATARS = False
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
REQUIRE_EMAIL_VERIFICATION = False
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": "channels.layers.InMemoryChannelLayer",
    }
}
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "pulsecircle-test",
    }
}
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        "auth": "1000/min",
        "write": "1000/min",
        "search": "1000/min",
        "messages": "1000/min",
    },
}
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
