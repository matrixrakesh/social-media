from django.db import IntegrityError, transaction
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.common.throttling import WriteRateThrottle
from apps.posts.services import can_view_post
from apps.reactions.models import Reaction


class ReactionInputSerializer(serializers.Serializer):
    reaction_type = serializers.ChoiceField(choices=Reaction.ReactionType.choices)


class ReactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reaction
        fields = ("id", "post_id", "user_id", "reaction_type", "updated_at")
        read_only_fields = fields


class PostReactionView(APIView):
    """Create/update (PUT) or remove (DELETE) the current user's reaction on a visible post."""

    permission_classes = [IsAuthenticated]
    throttle_classes = [WriteRateThrottle]

    @extend_schema(request=ReactionInputSerializer, responses={200: ReactionSerializer})
    def put(self, request, post_id: int):
        post = can_view_post(request.user, post_id)
        if post is None:
            return Response({"detail": "Post not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = ReactionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        reaction_type = serializer.validated_data["reaction_type"]

        with transaction.atomic():
            try:
                with transaction.atomic():
                    reaction, created = Reaction.objects.update_or_create(
                        post=post,
                        user=request.user,
                        defaults={"reaction_type": reaction_type},
                    )
            except IntegrityError:
                reaction = Reaction.objects.filter(post=post, user=request.user).get()
                reaction.reaction_type = reaction_type
                reaction.save(update_fields=["reaction_type", "updated_at"])
                created = False

        if created and post.author_id != request.user.id:
            from apps.notifications.services import create_notification

            create_notification(
                recipient=post.author,
                actor=request.user,
                notification_type="reaction",
                target_type="post",
                target_id=post.id,
                summary=f"@{request.user.username} reacted to your post.",
            )

        return Response(ReactionSerializer(reaction).data, status=status.HTTP_200_OK)

    @extend_schema(responses={204: None})
    def delete(self, request, post_id: int):
        post = can_view_post(request.user, post_id)
        if post is None:
            return Response({"detail": "Post not found."}, status=status.HTTP_404_NOT_FOUND)
        Reaction.objects.filter(post=post, user=request.user).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
