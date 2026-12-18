from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from rest_framework import serializers
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

User = get_user_model()


class UserSummarySerializer(serializers.ModelSerializer):
    """Safe public/authenticated summary of a User account."""

    display_name = serializers.SerializerMethodField()
    avatar = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "username", "email", "is_email_verified", "is_staff", "display_name", "avatar")
        read_only_fields = fields

    def get_display_name(self, obj) -> str:
        profile = getattr(obj, "profile", None)
        return profile.display_name if profile and profile.display_name else obj.username

    def get_avatar(self, obj) -> str | None:
        profile = getattr(obj, "profile", None)
        if profile and profile.avatar:
            return profile.avatar.url
        return None


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    display_name = serializers.CharField(max_length=80, required=False, allow_blank=True)

    class Meta:
        model = User
        fields = ("email", "username", "password", "display_name")

    def to_internal_value(self, data):
        mutable = dict(data) if hasattr(data, "items") else data
        if isinstance(mutable, dict):
            if isinstance(mutable.get("email"), str):
                mutable["email"] = mutable["email"].strip().lower()
            if isinstance(mutable.get("username"), str):
                mutable["username"] = mutable["username"].strip().lower()
        return super().to_internal_value(mutable)

    def validate_email(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(email=normalized).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized

    def validate_username(self, value: str) -> str:
        normalized = value.strip().lower()
        if User.objects.filter(username=normalized).exists():
            raise serializers.ValidationError("This username is already taken.")
        return normalized

    def validate_password(self, value: str) -> str:
        validate_password(value)
        return value

    def create(self, validated_data):
        display_name = validated_data.pop("display_name", "").strip()
        user = User.objects.create_user(
            email=validated_data["email"],
            username=validated_data["username"],
            password=validated_data["password"],
        )
        if display_name and hasattr(user, "profile"):
            user.profile.display_name = display_name
            user.profile.save(update_fields=["display_name", "updated_at"])
        return user


class EmailTokenObtainSerializer(TokenObtainPairSerializer):
    def validate(self, attrs):
        attrs[self.username_field] = attrs[self.username_field].strip().lower()
        data = super().validate(attrs)
        if getattr(settings, "REQUIRE_EMAIL_VERIFICATION", False) and not self.user.is_email_verified:
            raise AuthenticationFailed("Please verify your email address before signing in.")
        data["user"] = UserSummarySerializer(self.user).data
        return data


class WebSocketTicketSerializer(serializers.Serializer):
    ticket = serializers.CharField()
    expires_in = serializers.IntegerField()


class TokenResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    user = UserSummarySerializer()


class AccessTokenResponseSerializer(serializers.Serializer):
    access = serializers.CharField()


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField()

    def validate_token(self, value: str) -> dict:
        try:
            return signing.loads(value, salt="email-verify", max_age=60 * 60 * 48)
        except signing.BadSignature as exc:
            raise serializers.ValidationError("Invalid or expired email verification token.") from exc


class PasswordResetRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.IntegerField(min_value=1)
    token = serializers.CharField()
    new_password = serializers.CharField(min_length=8, write_only=True)

    def validate(self, attrs):
        user = User.objects.filter(pk=attrs["uid"], is_active=True).first()
        if not user or not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError({"token": "Invalid or expired password reset token."})
        validate_password(attrs["new_password"], user=user)
        attrs["target_user"] = user
        return attrs


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(write_only=True)
    new_password = serializers.CharField(min_length=8, write_only=True)

    def validate_old_password(self, value: str) -> str:
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value

    def validate_new_password(self, value: str) -> str:
        validate_password(value, user=self.context["request"].user)
        return value
