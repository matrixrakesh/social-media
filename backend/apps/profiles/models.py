from django.conf import settings
from django.db import models

from apps.common.validators import validate_image_upload


class UserProfile(models.Model):
    """Public/controlled profile information for a registered user."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    display_name = models.CharField(max_length=80, blank=True)
    bio = models.TextField(max_length=500, blank=True)
    location = models.CharField(max_length=120, blank=True)
    website = models.URLField(blank=True)
    avatar = models.ImageField(
        upload_to="avatars/%Y/%m/",
        null=True,
        blank=True,
        validators=[validate_image_upload],
    )
    cover_image = models.ImageField(
        upload_to="covers/%Y/%m/",
        null=True,
        blank=True,
        validators=[validate_image_upload],
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Profile<{self.user.username}>"


class PrivacySettings(models.Model):
    """Per-user visibility and default audience preferences."""

    class Audience(models.TextChoices):
        PUBLIC = "public", "Public"
        FRIENDS = "friends", "Friends"
        PRIVATE = "private", "Private"

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="privacy",
    )
    profile_visibility = models.CharField(
        max_length=20,
        choices=Audience.choices,
        default=Audience.PUBLIC,
    )
    default_post_audience = models.CharField(
        max_length=20,
        choices=Audience.choices,
        default=Audience.FRIENDS,
    )
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Privacy<{self.user.username}:{self.profile_visibility}>"
