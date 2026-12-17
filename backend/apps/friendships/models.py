from django.conf import settings
from django.db import models
from django.db.models import F, Q


class FriendRequest(models.Model):
    """Directional friend request with explicit state lifecycle."""

    class Status(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        REJECTED = "rejected", "Rejected"
        CANCELLED = "cancelled", "Cancelled"

    sender = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sent_friend_requests",
    )
    receiver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="received_friend_requests",
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(sender=F("receiver")),
                name="friendships_request_not_self",
            ),
        ]

    def __str__(self):
        return f"FR<{self.sender_id}->{self.receiver_id}:{self.status}>"


class Friendship(models.Model):
    """Undirected accepted friendship stored canonically with user_low_id < user_high_id."""

    user_low = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="friendships_as_low",
    )
    user_high = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="friendships_as_high",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["user_low", "user_high"],
                name="friendships_unique_canonical_pair",
            ),
            models.CheckConstraint(
                condition=Q(user_low__lt=F("user_high")),
                name="friendships_user_low_lt_high",
            ),
        ]

    def __str__(self):
        return f"Friend<{self.user_low_id},{self.user_high_id}>"


class Follow(models.Model):
    """One-directional follow relationship independent of friendship."""

    follower = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="following_relations",
    )
    followed = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="follower_relations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["follower", "followed"],
                name="friendships_unique_follow",
            ),
            models.CheckConstraint(
                condition=~Q(follower=F("followed")),
                name="friendships_follow_not_self",
            ),
        ]


class BlockedUser(models.Model):
    """Blocking relationship taking precedence over follows, friendships, search, and messaging."""

    blocker = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blocked_users",
    )
    blocked = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="blocked_by_users",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["blocker", "blocked"],
                name="friendships_unique_block",
            ),
            models.CheckConstraint(
                condition=~Q(blocker=F("blocked")),
                name="friendships_block_not_self",
            ),
        ]
