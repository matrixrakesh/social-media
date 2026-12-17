from .base import *  # noqa: F401, F403

DEBUG = False
PULSE_ASSIGN_DEFAULT_AVATARS = False
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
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
