from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count
from django.utils import timezone

from apps.common.exceptions import DomainError, DomainPermissionError
from apps.friendships.services import is_blocked_between
from apps.messaging.models import Conversation, ConversationParticipant, Message
from apps.notifications.services import create_notification

User = get_user_model()


@transaction.atomic
def get_or_create_direct_conversation(*, user, recipient_id: int) -> tuple[Conversation, bool]:
    if user.id == recipient_id:
        raise DomainError("Cannot create a conversation with yourself.", code="self_conversation")

    other = User.objects.filter(pk=recipient_id, is_active=True).first()
    if other is None:
        raise DomainError("Recipient user not found.", code="not_found")

    if is_blocked_between(user.id, other.id):
        raise DomainPermissionError("Messaging unavailable due to blocking settings.")

    # Deterministic user lock order prevents duplicate concurrent 1:1 conversation creation.
    low_id, high_id = (user.id, other.id) if user.id < other.id else (other.id, user.id)
    list(User.objects.select_for_update().filter(pk__in=[low_id, high_id]).order_by("id"))

    existing = (
        Conversation.objects.annotate(p_count=Count("participants"))
        .filter(p_count=2)
        .filter(participants__user_id=user.id)
        .filter(participants__user_id=other.id)
        .first()
    )
    if existing is not None:
        return existing, False

    conv = Conversation.objects.create()
    ConversationParticipant.objects.create(conversation=conv, user=user)
    ConversationParticipant.objects.create(conversation=conv, user=other)
    return conv, True


def verify_conversation_access(*, user_id: int, conversation_id: int) -> Conversation:
    conv = Conversation.objects.filter(
        pk=conversation_id,
        participants__user_id=user_id,
    ).first()
    if conv is None:
        raise DomainError("Conversation not found.", code="not_found")

    other_ids = list(
        conv.participants.exclude(user_id=user_id).values_list("user_id", flat=True)
    )
    for other_id in other_ids:
        if is_blocked_between(user_id, other_id):
            raise DomainPermissionError("Conversation unavailable due to blocking settings.")
    return conv


@transaction.atomic
def send_message(*, sender, conversation_id: int, body: str) -> Message:
    clean_body = (body or "").strip()
    if not clean_body:
        raise DomainError("Message body cannot be blank.", code="empty_message")
    if len(clean_body) > 2000:
        raise DomainError("Message body must be 2000 characters or fewer.", code="message_too_long")

    conv = verify_conversation_access(user_id=sender.id, conversation_id=conversation_id)
    msg = Message.objects.create(conversation=conv, sender=sender, body=clean_body)
    Conversation.objects.filter(pk=conv.pk).update(updated_at=timezone.now())

    for participant in conv.participants.select_related("user").exclude(user_id=sender.id):
        create_notification(
            recipient=participant.user,
            actor=sender,
            notification_type="message",
            target_type="conversation",
            target_id=conv.id,
            summary=f"@{sender.username} sent you a message.",
        )

    return Message.objects.select_related("sender__profile").get(pk=msg.pk)
