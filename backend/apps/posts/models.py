from django.conf import settings
from django.db import models


class Post(models.Model):
    """User-authored post with explicit audience visibility and moderation status."""

    class Audience(models.TextChoices):
        PUBLIC = "public", "Public"
        FRIENDS = "friends", "Friends"
        PRIVATE = "private", "Private"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        HIDDEN = "hidden", "Hidden"
        DELETED = "deleted", "Deleted"

    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="posts",
    )
    body = models.TextField(max_length=5000, blank=True)
    audience = models.CharField(
        max_length=20,
        choices=Audience.choices,
        default=Audience.FRIENDS,
    )
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.ACTIVE,
        db_index=True,
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [
            models.Index(fields=["author", "created_at"], name="posts_author_created_idx"),
            models.Index(fields=["audience", "created_at"], name="posts_audience_created_idx"),
        ]

    def __str__(self):
        return f"Post<{self.id}> by @{self.author.username}"


class PostMedia(models.Model):
    """Media metadata and uploaded file reference attached to a Post."""

    class MediaType(models.TextChoices):
        IMAGE = "image", "Image"
        VIDEO = "video", "Video"

    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="media")
    file = models.FileField(upload_to="posts/%Y/%m/")
    media_type = models.CharField(max_length=16, choices=MediaType.choices, default=MediaType.IMAGE)
    size_bytes = models.PositiveBigIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"PostMedia<{self.media_type}:{self.post_id}>"


class SharedPost(models.Model):
    """Attribution record when a user shares an eligible original post."""

    post = models.OneToOneField(
        Post,
        on_delete=models.CASCADE,
        related_name="share_info",
    )
    sharer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="shared_posts",
    )
    original_post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name="shares",
    )
    caption = models.TextField(max_length=2000, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"Share<{self.sharer_id}->{self.original_post_id}>"
