from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import RegexValidator
from django.db import models


class UserManager(BaseUserManager):
    """Custom manager using normalized email for login and unique handle."""

    use_in_migrations = True

    def _create_user(self, email: str, username: str, password: str | None, **extra_fields):
        if not email:
            raise ValueError("Email address is required.")
        if not username:
            raise ValueError("Username handle is required.")
        normalized_email = self.normalize_email(email).lower()
        normalized_username = username.strip().lower()
        user = self.model(email=normalized_email, username=normalized_username, **extra_fields)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_user(self, email: str, username: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, username, password, **extra_fields)

    def create_superuser(self, email: str, username: str, password: str, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_email_verified", True)
        return self._create_user(email, username, password, **extra_fields)


username_validator = RegexValidator(
    regex=r"^[a-z0-9_]{3,30}$",
    message="Username must be 3-30 lowercase alphanumeric characters or underscores.",
)


class User(AbstractUser):
    """Primary user model authenticating by normalized email address."""

    email = models.EmailField(unique=True)
    username = models.CharField(
        max_length=30,
        unique=True,
        validators=[username_validator],
    )
    is_email_verified = models.BooleanField(default=False)
    deactivated_at = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    objects = UserManager()

    def save(self, *args, **kwargs):
        self.email = (self.email or "").strip().lower()
        self.username = (self.username or "").strip().lower()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"@{self.username} ({self.email})"
