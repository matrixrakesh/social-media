from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.profiles.avatars import ensure_user_dummy_pictures
from apps.profiles.models import PrivacySettings, UserProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_profile_and_privacy(sender, instance, created, **kwargs):
    if created:
        profile, _ = UserProfile.objects.get_or_create(
            user=instance,
            defaults={"display_name": instance.username},
        )
        PrivacySettings.objects.get_or_create(user=instance)
        if getattr(settings, "PULSE_ASSIGN_DEFAULT_AVATARS", False):
            ensure_user_dummy_pictures(profile)
