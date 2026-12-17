from django.contrib.auth import get_user_model
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.friendships.services import are_friends, is_blocked_between
from apps.profiles.models import PrivacySettings, UserProfile
from apps.profiles.serializers import (
    PrivacySettingsSerializer,
    PublicProfileSerializer,
    UserProfileSerializer,
)

User = get_user_model()


class MyProfileView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the authenticated user's profile (including avatar/cover uploads)."""

    permission_classes = [IsAuthenticated]
    serializer_class = UserProfileSerializer
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        profile, _ = UserProfile.objects.select_related("user", "user__privacy").get_or_create(
            user=self.request.user,
            defaults={"display_name": self.request.user.username},
        )
        PrivacySettings.objects.get_or_create(user=self.request.user)
        return profile


class MyPrivacySettingsView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the authenticated user's privacy defaults."""

    permission_classes = [IsAuthenticated]
    serializer_class = PrivacySettingsSerializer
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        privacy, _ = PrivacySettings.objects.get_or_create(user=self.request.user)
        return privacy


class UserProfileDetailView(APIView):
    """Retrieve another active user's profile subject to blocking and privacy rules."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: PublicProfileSerializer})
    def get(self, request, user_id: int):
        target = get_object_or_404(
            User.objects.select_related("profile", "privacy"),
            pk=user_id,
            is_active=True,
        )
        if target.id != request.user.id and is_blocked_between(request.user.id, target.id):
            return Response({"detail": "Profile not found."}, status=status.HTTP_404_NOT_FOUND)

        visibility = getattr(getattr(target, "privacy", None), "profile_visibility", PrivacySettings.Audience.PUBLIC)
        if target.id != request.user.id:
            if visibility == PrivacySettings.Audience.PRIVATE:
                return Response(
                    {"detail": "This profile is private."},
                    status=status.HTTP_403_FORBIDDEN,
                )
            if visibility == PrivacySettings.Audience.FRIENDS and not are_friends(request.user.id, target.id):
                return Response(
                    {"detail": "This profile is visible to friends only."},
                    status=status.HTTP_403_FORBIDDEN,
                )

        profile, _ = UserProfile.objects.get_or_create(
            user=target, defaults={"display_name": target.username}
        )
        return Response(
            PublicProfileSerializer(profile, context={"request": request}).data,
            status=status.HTTP_200_OK,
        )
