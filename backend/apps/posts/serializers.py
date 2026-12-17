from rest_framework import serializers

from apps.accounts.serializers import UserSummarySerializer
from apps.posts.models import Post, PostMedia, SharedPost


class PostMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostMedia
        fields = ("id", "file", "media_type", "size_bytes", "created_at")
        read_only_fields = fields


class OriginalPostPreviewSerializer(serializers.ModelSerializer):
    author = UserSummarySerializer(read_only=True)
    media = PostMediaSerializer(many=True, read_only=True)

    class Meta:
        model = Post
        fields = ("id", "author", "body", "audience", "media", "created_at")
        read_only_fields = fields


class SharedPostSerializer(serializers.ModelSerializer):
    original_post = OriginalPostPreviewSerializer(read_only=True)

    class Meta:
        model = SharedPost
        fields = ("id", "original_post", "caption", "created_at")
        read_only_fields = fields


class PostSerializer(serializers.ModelSerializer):
    author = UserSummarySerializer(read_only=True)
    media = PostMediaSerializer(many=True, read_only=True)
    share_info = SharedPostSerializer(read_only=True)
    reaction_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()
    viewer_reaction = serializers.SerializerMethodField()

    class Meta:
        model = Post
        fields = (
            "id",
            "author",
            "body",
            "audience",
            "status",
            "media",
            "share_info",
            "reaction_count",
            "comment_count",
            "viewer_reaction",
            "created_at",
            "updated_at",
        )
        read_only_fields = fields

    def get_reaction_count(self, obj) -> int:
        val = getattr(obj, "reactions_count", None)
        return int(val) if val is not None else obj.reactions.count()

    def get_comment_count(self, obj) -> int:
        val = getattr(obj, "comments_count", None)
        return int(val) if val is not None else obj.comments.filter(is_deleted=False).count()

    def get_viewer_reaction(self, obj) -> str | None:
        cached = getattr(obj, "viewer_reactions", None)
        if cached is not None:
            return cached[0].reaction_type if cached else None
        request = self.context.get("request")
        viewer = getattr(request, "user", None)
        if not viewer or not viewer.is_authenticated:
            return None
        reaction = obj.reactions.filter(user=viewer).first()
        return reaction.reaction_type if reaction else None


class PostCreateSerializer(serializers.Serializer):
    body = serializers.CharField(max_length=5000, required=False, allow_blank=True, default="")
    audience = serializers.ChoiceField(choices=Post.Audience.choices, required=False)


class PostUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Post
        fields = ("body", "audience")


class PostShareSerializer(serializers.Serializer):
    caption = serializers.CharField(max_length=2000, required=False, allow_blank=True, default="")
    audience = serializers.ChoiceField(choices=Post.Audience.choices, default=Post.Audience.FRIENDS)
