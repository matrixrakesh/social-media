from django.contrib.auth import get_user_model
from django.db.models import Q
from rest_framework import generics
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from apps.accounts.serializers import UserSummarySerializer
from apps.common.throttling import SearchRateThrottle
from apps.friendships.services import get_blocked_user_ids, get_friend_ids
from apps.posts.models import Post
from apps.posts.serializers import PostSerializer
from apps.posts.services import visible_posts_queryset
from apps.profiles.models import PrivacySettings

User = get_user_model()


def _validate_query(raw: str | None) -> str:
    q = (raw or "").strip()
    if not q:
        raise ValidationError({"q": "Search query 'q' is required."})
    if len(q) > 100:
        raise ValidationError({"q": "Search query must be 100 characters or fewer."})
    return q


class UserSearchView(generics.ListAPIView):
    """Search active, unblocked users while respecting profile privacy settings."""

    permission_classes = [IsAuthenticated]
    serializer_class = UserSummarySerializer
    throttle_classes = [SearchRateThrottle]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return User.objects.none()
        q = _validate_query(self.request.query_params.get("q"))
        viewer = self.request.user
        blocked_ids = get_blocked_user_ids(viewer.id)
        friend_ids = get_friend_ids(viewer.id)

        visibility_filter = (
            Q(id=viewer.id)
            | Q(privacy__profile_visibility=PrivacySettings.Audience.PUBLIC)
            | (Q(privacy__profile_visibility=PrivacySettings.Audience.FRIENDS) & Q(id__in=friend_ids))
        )
        return (
            User.objects.filter(is_active=True)
            .exclude(id__in=blocked_ids)
            .filter(visibility_filter)
            .filter(Q(username__icontains=q) | Q(profile__display_name__icontains=q))
            .select_related("profile", "privacy")
            .distinct()
            .order_by("username")
        )


class PostSearchView(generics.ListAPIView):
    """Search visible posts respecting audience, blocking, and moderation rules."""

    permission_classes = [IsAuthenticated]
    serializer_class = PostSerializer
    throttle_classes = [SearchRateThrottle]

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Post.objects.none()
        q = _validate_query(self.request.query_params.get("q"))
        return visible_posts_queryset(self.request.user).filter(
            Q(body__icontains=q)
            | Q(author__username__icontains=q)
            | Q(author__profile__display_name__icontains=q)
        )
