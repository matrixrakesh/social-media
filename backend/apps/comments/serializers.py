from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.accounts.serializers import UserSummarySerializer
from apps.comments.models import Comment


class CommentReplySerializer(serializers.ModelSerializer):
    author = UserSummarySerializer(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "post_id", "parent_id", "author", "body", "created_at", "updated_at")
        read_only_fields = fields


class CommentSerializer(serializers.ModelSerializer):
    author = UserSummarySerializer(read_only=True)
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ("id", "post_id", "parent_id", "author", "body", "replies", "created_at", "updated_at")
        read_only_fields = fields

    @extend_schema_field(CommentReplySerializer(many=True))
    def get_replies(self, obj):
        active_replies = [r for r in obj.replies.all() if not r.is_deleted and r.author.is_active]
        return CommentReplySerializer(active_replies, many=True).data


class CommentCreateSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=2000, min_length=1)
    parent_id = serializers.IntegerField(min_value=1, required=False, allow_null=True)


class CommentUpdateSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=2000, min_length=1)
