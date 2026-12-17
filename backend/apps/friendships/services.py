from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.db.models import Q

from apps.common.exceptions import DomainConflictError, DomainPermissionError, DomainError
from apps.friendships.models import BlockedUser, Follow, FriendRequest, Friendship

User = get_user_model()


def canonical_pair(user_a_id: int, user_b_id: int) -> tuple[int, int]:
    return (user_a_id, user_b_id) if user_a_id < user_b_id else (user_b_id, user_a_id)


def are_friends(user_a_id: int, user_b_id: int) -> bool:
    if user_a_id == user_b_id:
        return False
    low_id, high_id = canonical_pair(user_a_id, user_b_id)
    return Friendship.objects.filter(user_low_id=low_id, user_high_id=high_id).exists()


def is_following(follower_id: int, followed_id: int) -> bool:
    return Follow.objects.filter(follower_id=follower_id, followed_id=followed_id).exists()


def get_friend_ids(user_id: int) -> set[int]:
    rows = Friendship.objects.filter(Q(user_low_id=user_id) | Q(user_high_id=user_id)).values_list(
        "user_low_id", "user_high_id"
    )
    return {high if low == user_id else low for low, high in rows}


def get_following_ids(user_id: int) -> set[int]:
    return set(Follow.objects.filter(follower_id=user_id).values_list("followed_id", flat=True))


def get_blocked_user_ids(user_id: int) -> set[int]:
    """Return IDs of users blocked by OR blocking the given user."""
    blocked_out = set(BlockedUser.objects.filter(blocker_id=user_id).values_list("blocked_id", flat=True))
    blocked_in = set(BlockedUser.objects.filter(blocked_id=user_id).values_list("blocker_id", flat=True))
    return blocked_out | blocked_in


def is_blocked_between(user_a_id: int, user_b_id: int) -> bool:
    return BlockedUser.objects.filter(
        Q(blocker_id=user_a_id, blocked_id=user_b_id)
        | Q(blocker_id=user_b_id, blocked_id=user_a_id)
    ).exists()


@transaction.atomic
def send_friend_request(*, sender, receiver_id: int) -> FriendRequest:
    if sender.id == receiver_id:
        raise DomainError("You cannot send a friend request to yourself.", code="self_request")

    receiver = User.objects.filter(pk=receiver_id, is_active=True).first()
    if receiver is None:
        raise DomainError("Target user not found.", code="not_found")

    if is_blocked_between(sender.id, receiver.id):
        raise DomainPermissionError("Friend requests are disabled due to blocking settings.")

    if are_friends(sender.id, receiver.id):
        raise DomainConflictError("You are already friends with this user.")

    existing = FriendRequest.objects.select_for_update().filter(
        status=FriendRequest.Status.PENDING
    ).filter(
        Q(sender=sender, receiver=receiver) | Q(sender=receiver, receiver=sender)
    ).first()
    if existing is not None:
        raise DomainConflictError("A pending friend request already exists between these users.")

    fr = FriendRequest.objects.create(sender=sender, receiver=receiver)
    from apps.notifications.services import create_notification

    create_notification(
        recipient=receiver,
        actor=sender,
        notification_type="friend_request",
        target_type="friend_request",
        target_id=fr.id,
        summary=f"@{sender.username} sent you a friend request.",
    )
    return fr


@transaction.atomic
def respond_friend_request(*, user, request_id: int, action: str) -> FriendRequest:
    fr = FriendRequest.objects.select_for_update().select_related("sender", "receiver").filter(pk=request_id).first()
    if fr is None:
        raise DomainError("Friend request not found.", code="not_found")

    if action in ("accept", "reject") and fr.receiver_id != user.id:
        raise DomainPermissionError("Only the recipient can accept or reject this request.")
    if action == "cancel" and fr.sender_id != user.id:
        raise DomainPermissionError("Only the sender can cancel this request.")

    if fr.status != FriendRequest.Status.PENDING:
        raise DomainConflictError(f"Cannot {action} a friend request with status '{fr.status}'.")

    if is_blocked_between(fr.sender_id, fr.receiver_id):
        raise DomainPermissionError("Action unavailable due to blocking settings.")

    if action == "accept":
        fr.status = FriendRequest.Status.ACCEPTED
        fr.save(update_fields=["status", "updated_at"])
        low_id, high_id = canonical_pair(fr.sender_id, fr.receiver_id)
        try:
            with transaction.atomic():
                Friendship.objects.get_or_create(user_low_id=low_id, user_high_id=high_id)
        except IntegrityError:
            pass
        from apps.notifications.services import create_notification

        create_notification(
            recipient=fr.sender,
            actor=fr.receiver,
            notification_type="friend_accept",
            target_type="user",
            target_id=fr.receiver_id,
            summary=f"@{fr.receiver.username} accepted your friend request.",
        )
    elif action == "reject":
        fr.status = FriendRequest.Status.REJECTED
        fr.save(update_fields=["status", "updated_at"])
    elif action == "cancel":
        fr.status = FriendRequest.Status.CANCELLED
        fr.save(update_fields=["status", "updated_at"])
    else:
        raise DomainError("Unsupported action.", code="invalid_action")

    return fr


@transaction.atomic
def remove_friendship(*, user, friend_user_id: int) -> None:
    low_id, high_id = canonical_pair(user.id, friend_user_id)
    deleted, _ = Friendship.objects.filter(user_low_id=low_id, user_high_id=high_id).delete()
    if not deleted:
        raise DomainError("Friendship does not exist.", code="not_found")


@transaction.atomic
def follow_user(*, follower, target_user_id: int) -> Follow:
    if follower.id == target_user_id:
        raise DomainError("You cannot follow yourself.", code="self_follow")
    target = User.objects.filter(pk=target_user_id, is_active=True).first()
    if target is None:
        raise DomainError("User not found.", code="not_found")
    if is_blocked_between(follower.id, target.id):
        raise DomainPermissionError("Follow unavailable due to blocking settings.")
    follow, _ = Follow.objects.get_or_create(follower=follower, followed=target)
    return follow


@transaction.atomic
def unfollow_user(*, follower, target_user_id: int) -> None:
    Follow.objects.filter(follower=follower, followed_id=target_user_id).delete()


@transaction.atomic
def block_user(*, blocker, target_user_id: int) -> BlockedUser:
    if blocker.id == target_user_id:
        raise DomainError("You cannot block yourself.", code="self_block")
    target = User.objects.filter(pk=target_user_id, is_active=True).first()
    if target is None:
        raise DomainError("User not found.", code="not_found")

    block, _ = BlockedUser.objects.get_or_create(blocker=blocker, blocked=target)
    low_id, high_id = canonical_pair(blocker.id, target.id)
    Friendship.objects.filter(user_low_id=low_id, user_high_id=high_id).delete()
    Follow.objects.filter(
        Q(follower=blocker, followed=target) | Q(follower=target, followed=blocker)
    ).delete()
    FriendRequest.objects.filter(status=FriendRequest.Status.PENDING).filter(
        Q(sender=blocker, receiver=target) | Q(sender=target, receiver=blocker)
    ).update(status=FriendRequest.Status.CANCELLED)
    return block


@transaction.atomic
def unblock_user(*, blocker, target_user_id: int) -> None:
    BlockedUser.objects.filter(blocker=blocker, blocked_id=target_user_id).delete()
