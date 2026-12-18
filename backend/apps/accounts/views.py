import logging
import secrets
from urllib.parse import quote

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core import signing
from django.core.cache import cache
from django.core.mail import send_mail
from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.serializers import (
    AccessTokenResponseSerializer,
    ChangePasswordSerializer,
    EmailTokenObtainSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    RegisterSerializer,
    TokenResponseSerializer,
    UserSummarySerializer,
    VerifyEmailSerializer,
    WebSocketTicketSerializer,
)
from apps.common.throttling import AuthRateThrottle

User = get_user_model()
logger = logging.getLogger(__name__)


def _send_transactional_email(subject: str, message: str, recipient: str) -> bool:
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
        return True
    except Exception:
        logger.exception("Failed to send transactional email '%s' to %s", subject, recipient)
        return False


def _send_verification_email(user) -> bool:
    verify_token = signing.dumps({"uid": user.pk, "email": user.email}, salt="email-verify")
    base_url = settings.FRONTEND_BASE_URL.rstrip("/")
    verify_url = f"{base_url}/verify-email?token={quote(verify_token)}"
    return _send_transactional_email(
        subject="Verify your PulseCircle email",
        message=f"Verify your email by opening: {verify_url}\n\nVerification token: {verify_token}",
        recipient=user.email,
    )


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.set_cookie(
        key=settings.JWT_REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.JWT_REFRESH_COOKIE_SECURE,
        samesite=settings.JWT_REFRESH_COOKIE_SAMESITE,
        path=settings.JWT_REFRESH_COOKIE_PATH,
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(
        key=settings.JWT_REFRESH_COOKIE_NAME,
        path=settings.JWT_REFRESH_COOKIE_PATH,
        samesite=settings.JWT_REFRESH_COOKIE_SAMESITE,
    )


def _blacklist_refresh_cookie(request) -> None:
    token_str = request.COOKIES.get(settings.JWT_REFRESH_COOKIE_NAME)
    if token_str:
        try:
            RefreshToken(token_str).blacklist()
        except TokenError:
            pass


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    @extend_schema(request=RegisterSerializer, responses={201: UserSummarySerializer})
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        _send_verification_email(user)
        return Response(UserSummarySerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [AuthRateThrottle]

    @extend_schema(request=EmailTokenObtainSerializer, responses={200: TokenResponseSerializer})
    def post(self, request):
        serializer = EmailTokenObtainSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        validated = serializer.validated_data
        response = Response(
            {"access": validated["access"], "user": validated["user"]},
            status=status.HTTP_200_OK,
        )
        _set_refresh_cookie(response, validated["refresh"])
        return response


class TokenRefreshCookieView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(request=None, responses={200: AccessTokenResponseSerializer})
    def post(self, request):
        refresh_token = request.COOKIES.get(settings.JWT_REFRESH_COOKIE_NAME)
        if not refresh_token:
            return Response(
                {"detail": "Refresh token cookie not provided."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = TokenRefreshSerializer(data={"refresh": refresh_token})
        try:
            serializer.is_valid(raise_exception=True)
        except TokenError:
            response = Response(
                {"detail": "Invalid or expired refresh token."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
            _clear_refresh_cookie(response)
            return response

        validated = serializer.validated_data
        response = Response({"access": validated["access"]}, status=status.HTTP_200_OK)
        if "refresh" in validated:
            _set_refresh_cookie(response, validated["refresh"])
        return response


class LogoutView(APIView):
    permission_classes = [AllowAny]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        _blacklist_refresh_cookie(request)
        response = Response(status=status.HTTP_204_NO_CONTENT)
        _clear_refresh_cookie(response)
        return response


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: UserSummarySerializer})
    def get(self, request):
        return Response(UserSummarySerializer(request.user).data, status=status.HTTP_200_OK)


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(request=VerifyEmailSerializer, responses={200: {"type": "object", "properties": {"detail": {"type": "string"}}}})
    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data["token"]
        user = User.objects.filter(pk=payload.get("uid"), email=payload.get("email")).first()
        if user is None:
            return Response({"detail": "Account not found."}, status=status.HTTP_400_BAD_REQUEST)
        if not user.is_email_verified:
            user.is_email_verified = True
            user.save(update_fields=["is_email_verified"])
        return Response({"detail": "Email verified successfully."}, status=status.HTTP_200_OK)


class ResendVerificationView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    @extend_schema(request=PasswordResetRequestSerializer, responses={200: {"type": "object", "properties": {"detail": {"type": "string"}}}})
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True, is_email_verified=False).first()
        if user:
            _send_verification_email(user)
        return Response(
            {"detail": "If an unverified active account exists for that email, a verification link has been sent."},
            status=status.HTTP_200_OK,
        )


class WebSocketTicketView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: WebSocketTicketSerializer})
    def post(self, request):
        ticket = secrets.token_urlsafe(32)
        ttl_seconds = 30
        cache.set(f"ws_ticket:{ticket}", request.user.pk, timeout=ttl_seconds)
        return Response({"ticket": ticket, "expires_in": ttl_seconds}, status=status.HTTP_200_OK)


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [AuthRateThrottle]

    @extend_schema(request=PasswordResetRequestSerializer, responses={200: {"type": "object", "properties": {"detail": {"type": "string"}}}})
    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        if user:
            token = default_token_generator.make_token(user)
            base_url = settings.FRONTEND_BASE_URL.rstrip("/")
            reset_url = f"{base_url}/reset-password?uid={user.pk}&token={quote(token)}"
            _send_transactional_email(
                subject="Reset your PulseCircle password",
                message=f"Reset your password here: {reset_url}\n\nReset credentials uid={user.pk} token={token}",
                recipient=user.email,
            )
        return Response(
            {"detail": "If an active account exists for that email, a reset link has been sent."},
            status=status.HTTP_200_OK,
        )


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @extend_schema(request=PasswordResetConfirmSerializer, responses={200: {"type": "object", "properties": {"detail": {"type": "string"}}}})
    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["target_user"]
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        return Response({"detail": "Password has been reset."}, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=ChangePasswordSerializer, responses={200: {"type": "object", "properties": {"detail": {"type": "string"}}}})
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        return Response({"detail": "Password updated."}, status=status.HTTP_200_OK)


class DeactivateAccountView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        request.user.is_active = False
        request.user.deactivated_at = timezone.now()
        request.user.save(update_fields=["is_active", "deactivated_at"])
        _blacklist_refresh_cookie(request)
        response = Response(status=status.HTTP_204_NO_CONTENT)
        _clear_refresh_cookie(response)
        return response
