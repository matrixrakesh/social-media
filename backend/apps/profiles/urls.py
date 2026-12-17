from django.urls import path

from apps.profiles.views import MyPrivacySettingsView, MyProfileView, UserProfileDetailView

urlpatterns = [
    path("me/", MyProfileView.as_view(), name="profile-me"),
    path("me/privacy/", MyPrivacySettingsView.as_view(), name="profile-privacy"),
    path("<int:user_id>/", UserProfileDetailView.as_view(), name="profile-detail"),
]
