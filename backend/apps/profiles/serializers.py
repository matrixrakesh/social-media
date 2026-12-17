from rest_framework import serializers

from apps.profiles.models import PrivacySettings, UserProfile


class PrivacySettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = PrivacySettings
        fields = ("profile_visibility", "default_post_audience", "updated_at")
        read_only_fields = ("updated_at",)


class UserProfileSerializer(serializers.ModelSerializer):
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    profile_visibility = serializers.CharField(source="user.privacy.profile_visibility", read_only=True)

    class Meta:
        model = UserProfile
        fields = (
            "user_id",
            "username",
            "display_name",
            "bio",
            "location",
            "website",
            "avatar",
            "cover_image",
            "profile_visibility",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("user_id", "username", "profile_visibility", "created_at", "updated_at")

    def to_representation(self, instance):
        data = super().to_representation(instance)
        data["avatar"] = instance.avatar.url if instance.avatar else None
        data["cover_image"] = instance.cover_image.url if instance.cover_image else None
        return data


class PublicProfileSerializer(UserProfileSerializer):
    relationship = serializers.SerializerMethodField()

    class Meta(UserProfileSerializer.Meta):
        fields = UserProfileSerializer.Meta.fields + ("relationship",)
        read_only_fields = fields

    def get_relationship(self, obj) -> dict:
        request = self.context.get("request")
        viewer = getattr(request, "user", None)
        if not viewer or not viewer.is_authenticated:
            return {"is_self": False, "is_friend": False, "is_following": False}
        if viewer.id == obj.user_id:
            return {"is_self": True, "is_friend": False, "is_following": False}
        from apps.friendships.services import are_friends, is_following

        return {
            "is_self": False,
            "is_friend": are_friends(viewer.id, obj.user_id),
            "is_following": is_following(viewer.id, obj.user_id),
        }
