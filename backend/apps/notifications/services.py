from apps.notifications.models import Notification


def create_notification(
    *,
    recipient,
    actor,
    notification_type: str,
    target_type: str,
    target_id: int,
    summary: str,
) -> Notification | None:
    if not recipient or not actor or recipient.id == actor.id or not recipient.is_active:
        return None
    return Notification.objects.create(
        recipient=recipient,
        actor=actor,
        notification_type=notification_type,
        target_type=target_type,
        target_id=target_id,
        summary=summary[:255],
    )
