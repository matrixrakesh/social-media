from django.contrib import admin

from apps.profiles.models import PrivacySettings, UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "display_name", "location", "updated_at")
    search_fields = ("user__username", "user__email", "display_name")


@admin.register(PrivacySettings)
class PrivacySettingsAdmin(admin.ModelAdmin):
    list_display = ("user", "profile_visibility", "default_post_audience", "updated_at")
    list_filter = ("profile_visibility", "default_post_audience")
