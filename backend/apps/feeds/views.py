from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from config.pagination import FeedCursorPagination
from apps.friendships.services import get_following_ids, get_friend_ids
from apps.posts.models import Post
from apps.posts.serializers import PostSerializer
from apps.posts.services import visible_posts_queryset


class NewsFeedView(generics.ListAPIView):
    """Chronological cursor-paginated feed for current user + permitted connections."""

    permission_classes = [IsAuthenticated]
    serializer_class = PostSerializer
    pagination_class = FeedCursorPagination

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return Post.objects.none()
        user = self.request.user
        author_ids = get_friend_ids(user.id) | get_following_ids(user.id) | {user.id}
        return visible_posts_queryset(user).filter(author_id__in=author_ids)
