from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers import UserSummarySerializer
from apps.messaging.models import Conversation, Message


class MessageSerializer(serializers.ModelSerializer):
    sender = UserSummarySerializer(read_only=True)

    class Meta:
        model = Message
        fields = ("id", "conversation_id", "sender", "body", "created_at", "read_at")
        read_only_fields = fields


class ConversationSerializer(serializers.ModelSerializer):
    participants = serializers.SerializerMethodField()
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ("id", "participants", "last_message", "created_at", "updated_at")
        read_only_fields = fields

    @extend_schema_field(UserSummarySerializer(many=True))
    def get_participants(self, obj):
        users = [p.user for p in obj.participants.select_related("user__profile").all()]
        return UserSummarySerializer(users, many=True).data

    @extend_schema_field(MessageSerializer(allow_null=True))
    def get_last_message(self, obj):
        last = obj.messages.select_related("sender__profile").order_by("-created_at", "-id").first()
        return MessageSerializer(last).data if last else None


class ConversationCreateSerializer(serializers.Serializer):
    recipient_id = serializers.IntegerField(min_value=1)


class MessageCreateSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=2000, min_length=1)
