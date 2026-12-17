from django.contrib.auth import get_user_model
from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.serializers import UserSummarySerializer
from apps.common.exceptions import DomainConflictError, DomainError, DomainPermissionError
from apps.friendships.models import BlockedUser, FriendRequest
from apps.friendships.serializers import (
    BlockedUserSerializer,
    FriendRequestCreateSerializer,
    FriendRequestSerializer,
)
from apps.friendships.services import (
    block_user,
    follow_user,
    get_blocked_user_ids,
    get_friend_ids,
    remove_friendship,
    respond_friend_request,
    send_friend_request,
    unblock_user,
    unfollow_user,
)

User = get_user_model()


def _domain_error_response(exc: DomainError) -> Response:
    if isinstance(exc, DomainPermissionError):
        return Response({"detail": exc.detail, "code": exc.code}, status=status.HTTP_403_FORBIDDEN)
    if isinstance(exc, DomainConflictError):
        return Response({"detail": exc.detail, "code": exc.code}, status=status.HTTP_409_CONFLICT)
    if exc.code == "not_found":
        return Response({"detail": exc.detail, "code": exc.code}, status=status.HTTP_404_NOT_FOUND)
    return Response({"detail": exc.detail, "code": exc.code}, status=status.HTTP_400_BAD_REQUEST)


class FriendListView(generics.ListAPIView):
    """List current user's accepted friends."""

    permission_classes = [IsAuthenticated]
    serializer_class = UserSummarySerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return User.objects.none()
        friend_ids = get_friend_ids(self.request.user.id)
        return (
            User.objects.filter(id__in=friend_ids, is_active=True)
            .select_related("profile")
            .order_by("username")
        )


class FriendSuggestionsView(generics.ListAPIView):
    """List active non-blocked, non-friend users without an existing pending request."""

    permission_classes = [IsAuthenticated]
    serializer_class = UserSummarySerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return User.objects.none()
        user_id = self.request.user.id
        pending_pairs = FriendRequest.objects.filter(
            status=FriendRequest.Status.PENDING
        ).filter(Q(sender_id=user_id) | Q(receiver_id=user_id)).values_list(
            "sender_id", "receiver_id"
        )
        pending_ids = {
            other if s == user_id else s
            for s, other in pending_pairs
        }
        excluded = (
            get_friend_ids(user_id)
            | get_blocked_user_ids(user_id)
            | pending_ids
            | {user_id}
        )
        return (
            User.objects.filter(is_active=True)
            .exclude(id__in=excluded)
            .select_related("profile")
            .order_by("username")
        )


class FriendRemoveView(APIView):
    """Remove an existing friendship."""

    permission_classes = [IsAuthenticated]

    @extend_schema(responses={204: None})
    def delete(self, request, user_id: int):
        try:
            remove_friendship(user=request.user, friend_user_id=user_id)
        except DomainError as exc:
            return _domain_error_response(exc)
        return Response(status=status.HTTP_204_NO_CONTENT)


class FriendRequestListCreateView(generics.ListCreateAPIView):
    """List sent/received friend requests or send a new request."""

    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return FriendRequestCreateSerializer
        return FriendRequestSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return FriendRequest.objects.none()
        direction = self.request.query_params.get("direction", "all")
        qs = FriendRequest.objects.select_related(
            "sender__profile", "receiver__profile"
        ).filter(status=FriendRequest.Status.PENDING)
        if direction == "received":
            return qs.filter(receiver=self.request.user)
        if direction == "sent":
            return qs.filter(sender=self.request.user)
        return qs.filter(Q(sender=self.request.user) | Q(receiver=self.request.user))

    @extend_schema(request=FriendRequestCreateSerializer, responses={201: FriendRequestSerializer})
    def create(self, request, *args, **kwargs):
        serializer = FriendRequestCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            fr = send_friend_request(
                sender=request.user,
                receiver_id=serializer.validated_data["receiver_id"],
            )
        except DomainError as exc:
            return _domain_error_response(exc)
        return Response(FriendRequestSerializer(fr).data, status=status.HTTP_201_CREATED)


class FriendRequestActionView(APIView):
    """Accept, reject, or cancel a pending friend request."""

    permission_classes = [IsAuthenticated]
    action_name: str = ""

    @extend_schema(request=None, responses={200: FriendRequestSerializer})
    def post(self, request, pk: int):
        try:
            fr = respond_friend_request(user=request.user, request_id=pk, action=self.action_name)
        except DomainError as exc:
            return _domain_error_response(exc)
        return Response(FriendRequestSerializer(fr).data, status=status.HTTP_200_OK)


class FollowUserView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: {"type": "object", "properties": {"following": {"type": "boolean"}}}})
    def post(self, request, user_id: int):
        try:
            follow_user(follower=request.user, target_user_id=user_id)
        except DomainError as exc:
            return _domain_error_response(exc)
        return Response({"following": True}, status=status.HTTP_200_OK)

    @extend_schema(responses={204: None})
    def delete(self, request, user_id: int):
        unfollow_user(follower=request.user, target_user_id=user_id)
        return Response(status=status.HTTP_204_NO_CONTENT)


class BlockedUserListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = BlockedUserSerializer

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            return BlockedUser.objects.none()
        return BlockedUser.objects.filter(blocker=self.request.user).select_related("blocked__profile")


class BlockUserView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={200: {"type": "object", "properties": {"blocked": {"type": "boolean"}}}})
    def post(self, request, user_id: int):
        try:
            block_user(blocker=request.user, target_user_id=user_id)
        except DomainError as exc:
            return _domain_error_response(exc)
        return Response({"blocked": True}, status=status.HTTP_200_OK)

    @extend_schema(responses={204: None})
    def delete(self, request, user_id: int):
        unblock_user(blocker=request.user, target_user_id=user_id)
        return Response(status=status.HTTP_204_NO_CONTENT)
