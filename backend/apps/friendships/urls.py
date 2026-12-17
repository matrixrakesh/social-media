from django.urls import path

from apps.friendships.views import (
    BlockedUserListView,
    BlockUserView,
    FollowUserView,
    FriendListView,
    FriendRemoveView,
    FriendRequestActionView,
    FriendRequestListCreateView,
    FriendSuggestionsView,
)

urlpatterns = [
    path("friends/", FriendListView.as_view(), name="friend-list"),
    path("friends/suggestions/", FriendSuggestionsView.as_view(), name="friend-suggestions"),
    path("friends/<int:user_id>/", FriendRemoveView.as_view(), name="friend-remove"),
    path("friend-requests/", FriendRequestListCreateView.as_view(), name="friend-request-list"),
    path(
        "friend-requests/<int:pk>/accept/",
        FriendRequestActionView.as_view(action_name="accept"),
        name="friend-request-accept",
    ),
    path(
        "friend-requests/<int:pk>/reject/",
        FriendRequestActionView.as_view(action_name="reject"),
        name="friend-request-reject",
    ),
    path(
        "friend-requests/<int:pk>/cancel/",
        FriendRequestActionView.as_view(action_name="cancel"),
        name="friend-request-cancel",
    ),
    path("users/<int:user_id>/follow/", FollowUserView.as_view(), name="user-follow"),
    path("users/<int:user_id>/block/", BlockUserView.as_view(), name="user-block"),
    path("blocks/", BlockedUserListView.as_view(), name="block-list"),
]
