from rest_framework import serializers

from apps.accounts.serializers import UserSummarySerializer
from apps.friendships.models import BlockedUser, FriendRequest


class FriendRequestSerializer(serializers.ModelSerializer):
    sender = UserSummarySerializer(read_only=True)
    receiver = UserSummarySerializer(read_only=True)

    class Meta:
        model = FriendRequest
        fields = ("id", "sender", "receiver", "status", "created_at", "updated_at")
        read_only_fields = fields


class FriendRequestCreateSerializer(serializers.Serializer):
    receiver_id = serializers.IntegerField(min_value=1)


class BlockedUserSerializer(serializers.ModelSerializer):
    blocked = UserSummarySerializer(read_only=True)

    class Meta:
        model = BlockedUser
        fields = ("id", "blocked", "created_at")
        read_only_fields = fields
