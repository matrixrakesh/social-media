from django.conf import settings
from django.db import models


class Notification(models.Model):
    """Per-user activity notification preserving privacy (safe summary text)."""

    class NotificationType(models.TextChoices):
        FRIEND_REQUEST = "friend_request", "Friend Request"
        FRIEND_ACCEPT = "friend_accept", "Friend Accepted"
        REACTION = "reaction", "Reaction"
        COMMENT = "comment", "Comment"
        REPLY = "reply", "Reply"
        POST_SHARE = "post_share", "Post Share"
        MESSAGE = "message", "Message"

    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="triggered_notifications",
    )
    notification_type = models.CharField(max_length=32, choices=NotificationType.choices)
    target_type = models.CharField(max_length=32)
    target_id = models.PositiveBigIntegerField()
    summary = models.CharField(max_length=255)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(
                fields=["recipient", "read_at", "created_at"],
                name="notif_recip_read_created_idx",
            ),
        ]

    def __str__(self):
        return f"Notif<{self.notification_type}->{self.recipient_id}>"
