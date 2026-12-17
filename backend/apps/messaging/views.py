from asgiref.sync import async_to_sync
from channels.layers import get_channel_layer
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.common.exceptions import DomainError, DomainPermissionError
from apps.common.throttling import MessageRateThrottle
from apps.messaging.models import Conversation, Message
from apps.messaging.serializers import (
    ConversationCreateSerializer,
    ConversationSerializer,
    MessageCreateSerializer,
    MessageSerializer,
)
from apps.messaging.services import (
    get_or_create_direct_conversation,
    send_message,
    verify_conversation_access,
)


def _err(exc: DomainError) -> Response:
    if isinstance(exc, DomainPermissionError):
        return Response({"detail": exc.detail, "code": exc.code}, status=status.HTTP_403_FORBIDDEN)
    if exc.code == "not_found":
        return Response({"detail": exc.detail, "code": exc.code}, status=status.HTTP_404_NOT_FOUND)
    return Response({"detail": exc.detail, "code": exc.code}, status=status.HTTP_400_BAD_REQUEST)


class ConversationListCreateView(generics.ListCreateAPIView):
    """List current user's conversations or open/retrieve a 1:1 conversation."""

    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ConversationCreateSerializer
        return ConversationSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Conversation.objects.none()
        return (
            Conversation.objects.filter(participants__user=self.request.user)
            .prefetch_related("participants__user__profile")
            .distinct()
            .order_by("-updated_at", "-id")
        )

    @extend_schema(request=ConversationCreateSerializer, responses={201: ConversationSerializer, 200: ConversationSerializer})
    def create(self, request, *args, **kwargs):
        serializer = ConversationCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            conv, created = get_or_create_direct_conversation(
                user=request.user,
                recipient_id=serializer.validated_data["recipient_id"],
            )
        except DomainError as exc:
            return _err(exc)
        status_code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(ConversationSerializer(conv).data, status=status_code)


class ConversationMessageListCreateView(generics.ListCreateAPIView):
    """Retrieve message history or send a persisted message via REST fallback."""

    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        if self.request.method == "POST":
            return [MessageRateThrottle()]
        return []

    def get_serializer_class(self):
        if self.request.method == "POST":
            return MessageCreateSerializer
        return MessageSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Message.objects.none()
        return (
            Message.objects.filter(conversation_id=self.kwargs["pk"])
            .select_related("sender__profile")
            .order_by("created_at", "id")
        )

    def list(self, request, *args, **kwargs):
        try:
            verify_conversation_access(user_id=request.user.id, conversation_id=kwargs["pk"])
        except DomainError as exc:
            return _err(exc)
        return super().list(request, *args, **kwargs)

    @extend_schema(request=MessageCreateSerializer, responses={201: MessageSerializer})
    def create(self, request, *args, **kwargs):
        serializer = MessageCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            msg = send_message(
                sender=request.user,
                conversation_id=kwargs["pk"],
                body=serializer.validated_data["body"],
            )
        except DomainError as exc:
            return _err(exc)

        data = MessageSerializer(msg).data
        channel_layer = get_channel_layer()
        if channel_layer is not None:
            async_to_sync(channel_layer.group_send)(
                f"conversation_{msg.conversation_id}",
                {
                    "type": "chat.message",
                    "event": {"type": "message.created", "message": data},
                },
            )
        return Response(data, status=status.HTTP_201_CREATED)
