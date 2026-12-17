from django.db import transaction
from django.db.models import Prefetch
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.comments.models import Comment
from apps.comments.serializers import (
    CommentCreateSerializer,
    CommentSerializer,
    CommentUpdateSerializer,
)
from apps.common.throttling import WriteRateThrottle
from apps.friendships.services import get_blocked_user_ids
from apps.posts.services import can_view_post


class PostCommentListCreateView(generics.ListCreateAPIView):
    """List top-level comments (with 1-level replies) or add a comment/reply on a visible post."""

    permission_classes = [IsAuthenticated]

    def get_throttles(self):
        if self.request.method == "POST":
            return [WriteRateThrottle()]
        return []

    def get_serializer_class(self):
        if self.request.method == "POST":
            return CommentCreateSerializer
        return CommentSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Comment.objects.none()
        post = can_view_post(self.request.user, self.kwargs["post_id"])
        if post is None:
            return Comment.objects.none()
        blocked_ids = get_blocked_user_ids(self.request.user.id)
        replies_qs = (
            Comment.objects.filter(is_deleted=False, author__is_active=True)
            .exclude(author_id__in=blocked_ids)
            .select_related("author__profile")
        )
        return (
            Comment.objects.filter(
                post=post,
                parent__isnull=True,
                is_deleted=False,
                author__is_active=True,
            )
            .exclude(author_id__in=blocked_ids)
            .select_related("author__profile")
            .prefetch_related(Prefetch("replies", queryset=replies_qs))
        )

    def list(self, request, *args, **kwargs):
        post = can_view_post(request.user, kwargs["post_id"])
        if post is None:
            return Response({"detail": "Post not found."}, status=status.HTTP_404_NOT_FOUND)
        return super().list(request, *args, **kwargs)

    @extend_schema(request=CommentCreateSerializer, responses={201: CommentSerializer})
    def create(self, request, *args, **kwargs):
        post = can_view_post(request.user, kwargs["post_id"])
        if post is None:
            return Response({"detail": "Post not found."}, status=status.HTTP_404_NOT_FOUND)

        serializer = CommentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        parent = None
        parent_id = serializer.validated_data.get("parent_id")
        if parent_id is not None:
            parent = Comment.objects.filter(
                pk=parent_id,
                post=post,
                is_deleted=False,
            ).first()
            if parent is None:
                return Response({"detail": "Parent comment not found."}, status=status.HTTP_404_NOT_FOUND)
            if parent.parent_id is not None:
                return Response(
                    {"detail": "Replies are limited to one nesting level.", "code": "max_reply_depth"},
                    status=status.HTTP_400_BAD_REQUEST,
                )

        with transaction.atomic():
            comment = Comment.objects.create(
                post=post,
                author=request.user,
                parent=parent,
                body=serializer.validated_data["body"].strip(),
            )
            from apps.notifications.services import create_notification

            if parent and parent.author_id != request.user.id:
                create_notification(
                    recipient=parent.author,
                    actor=request.user,
                    notification_type="reply",
                    target_type="comment",
                    target_id=comment.id,
                    summary=f"@{request.user.username} replied to your comment.",
                )
            elif not parent and post.author_id != request.user.id:
                create_notification(
                    recipient=post.author,
                    actor=request.user,
                    notification_type="comment",
                    target_type="post",
                    target_id=post.id,
                    summary=f"@{request.user.username} commented on your post.",
                )

        loaded = Comment.objects.select_related("author__profile").prefetch_related("replies").get(pk=comment.pk)
        return Response(CommentSerializer(loaded).data, status=status.HTTP_201_CREATED)


class CommentDetailView(APIView):
    """Edit own comment or delete comment (author or post owner)."""

    permission_classes = [IsAuthenticated]

    @extend_schema(request=CommentUpdateSerializer, responses={200: CommentSerializer})
    def patch(self, request, pk: int):
        comment = get_object_or_404(Comment.objects.select_related("author__profile", "post"), pk=pk, is_deleted=False)
        if can_view_post(request.user, comment.post_id) is None:
            return Response({"detail": "Comment not found."}, status=status.HTTP_404_NOT_FOUND)
        if comment.author_id != request.user.id:
            return Response(
                {"detail": "You can only edit your own comments.", "code": "permission_denied"},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = CommentUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        comment.body = serializer.validated_data["body"].strip()
        comment.save(update_fields=["body", "updated_at"])
        loaded = Comment.objects.select_related("author__profile").prefetch_related("replies").get(pk=comment.pk)
        return Response(CommentSerializer(loaded).data, status=status.HTTP_200_OK)

    @extend_schema(responses={204: None})
    def delete(self, request, pk: int):
        comment = get_object_or_404(Comment.objects.select_related("post"), pk=pk, is_deleted=False)
        if can_view_post(request.user, comment.post_id) is None:
            return Response({"detail": "Comment not found."}, status=status.HTTP_404_NOT_FOUND)
        if comment.author_id != request.user.id and comment.post.author_id != request.user.id:
            return Response(
                {"detail": "You do not have permission to delete this comment.", "code": "permission_denied"},
                status=status.HTTP_403_FORBIDDEN,
            )
        comment.is_deleted = True
        comment.save(update_fields=["is_deleted", "updated_at"])
        return Response(status=status.HTTP_204_NO_CONTENT)
