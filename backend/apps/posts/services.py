from django.db import transaction
from django.db.models import Count, Prefetch, Q

from apps.common.exceptions import DomainError, DomainPermissionError
from apps.common.validators import validate_post_media_upload
from apps.friendships.services import get_blocked_user_ids, get_friend_ids
from apps.posts.models import Post, PostMedia, SharedPost
from apps.reactions.models import Reaction


def visible_posts_queryset(viewer, *, include_annotations: bool = True):
    """Single source of truth for post visibility across posts, feed, search, comments, reactions."""
    blocked_ids = get_blocked_user_ids(viewer.id) if viewer and viewer.is_authenticated else set()
    friend_ids = get_friend_ids(viewer.id) if viewer and viewer.is_authenticated else set()

    if viewer and viewer.is_authenticated:
        own_or_public_or_friends = (
            Q(author=viewer)
            | Q(audience=Post.Audience.PUBLIC)
            | (Q(audience=Post.Audience.FRIENDS) & Q(author_id__in=friend_ids))
        )
        original_visible = (
            Q(share_info__isnull=True)
            | (
                Q(share_info__original_post__status=Post.Status.ACTIVE)
                & Q(share_info__original_post__author__is_active=True)
                & ~Q(share_info__original_post__author_id__in=blocked_ids)
                & (
                    Q(share_info__original_post__author=viewer)
                    | Q(share_info__original_post__audience=Post.Audience.PUBLIC)
                    | (
                        Q(share_info__original_post__audience=Post.Audience.FRIENDS)
                        & Q(share_info__original_post__author_id__in=friend_ids)
                    )
                )
            )
        )
    else:
        own_or_public_or_friends = Q(audience=Post.Audience.PUBLIC)
        original_visible = Q(share_info__isnull=True) | (
            Q(share_info__original_post__status=Post.Status.ACTIVE)
            & Q(share_info__original_post__author__is_active=True)
            & Q(share_info__original_post__audience=Post.Audience.PUBLIC)
        )

    qs = (
        Post.objects.filter(status=Post.Status.ACTIVE, author__is_active=True)
        .exclude(author_id__in=blocked_ids)
        .filter(own_or_public_or_friends)
        .filter(original_visible)
        .select_related(
            "author__profile",
            "share_info__original_post__author__profile",
            "share_info__sharer__profile",
        )
        .prefetch_related("media", "share_info__original_post__media")
    )
    if include_annotations:
        qs = qs.annotate(
            reactions_count=Count("reactions", distinct=True),
            comments_count=Count("comments", filter=Q(comments__is_deleted=False), distinct=True),
        )
        if viewer and viewer.is_authenticated:
            qs = qs.prefetch_related(
                Prefetch(
                    "reactions",
                    queryset=Reaction.objects.filter(user=viewer),
                    to_attr="viewer_reactions",
                )
            )
    return qs.order_by("-created_at", "-id")


def can_view_post(viewer, post_id: int) -> Post | None:
    return visible_posts_queryset(viewer, include_annotations=False).filter(pk=post_id).first()


@transaction.atomic
def create_post(*, author, body: str = "", audience: str | None = None, media_files: list | None = None) -> Post:
    clean_body = (body or "").strip()
    media_files = media_files or []
    if not clean_body and not media_files:
        raise DomainError("Post must contain text or at least one media attachment.", code="empty_post")

    if not audience:
        privacy = getattr(author, "privacy", None)
        audience = privacy.default_post_audience if privacy else Post.Audience.FRIENDS

    validated_media = []
    for file_obj in media_files[:4]:
        media_type = validate_post_media_upload(file_obj)
        validated_media.append((file_obj, media_type))

    post = Post.objects.create(author=author, body=clean_body, audience=audience)
    for file_obj, media_type in validated_media:
        PostMedia.objects.create(
            post=post,
            file=file_obj,
            media_type=media_type,
            size_bytes=file_obj.size,
        )
    return visible_posts_queryset(author).get(pk=post.pk)


@transaction.atomic
def share_post(*, sharer, original_post_id: int, caption: str = "", audience: str = Post.Audience.FRIENDS) -> Post:
    original = can_view_post(sharer, original_post_id)
    if original is None:
        raise DomainPermissionError("Post not found or not shareable due to visibility settings.")

    post = Post.objects.create(
        author=sharer,
        body=(caption or "").strip(),
        audience=audience,
    )
    SharedPost.objects.create(
        post=post,
        sharer=sharer,
        original_post=original,
        caption=(caption or "").strip(),
    )
    if original.author_id != sharer.id:
        from apps.notifications.services import create_notification

        create_notification(
            recipient=original.author,
            actor=sharer,
            notification_type="post_share",
            target_type="post",
            target_id=original.id,
            summary=f"@{sharer.username} shared your post.",
        )
    return visible_posts_queryset(sharer).get(pk=post.pk)
