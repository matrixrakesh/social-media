from channels.testing import WebsocketCommunicator
from django.contrib.auth import get_user_model
from django.urls import reverse
import pytest
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import AccessToken

from config.asgi import application
from apps.common.models import AuditEvent
from apps.posts.models import Post

User = get_user_model()


@pytest.mark.django_db
def test_messaging_rest_notifications_and_moderation_workflow():
    alice = User.objects.create_user(email="alice@example.com", username="alice", password="StrongPassword123!")
    bob = User.objects.create_user(email="bob@example.com", username="bob", password="StrongPassword123!")
    eve = User.objects.create_user(email="eve@example.com", username="eve", password="StrongPassword123!")
    mod = User.objects.create_user(email="mod@example.com", username="moderator1", password="StrongPassword123!", is_staff=True)

    alice_client = APIClient()
    alice_client.force_authenticate(user=alice)
    bob_client = APIClient()
    bob_client.force_authenticate(user=bob)
    eve_client = APIClient()
    eve_client.force_authenticate(user=eve)

    # Open 1:1 conversation (same pair retrieves existing)
    conv_res1 = alice_client.post(reverse("conversation-list"), {"recipient_id": bob.id}, format="json")
    assert conv_res1.status_code == 201
    conv_id = conv_res1.json()["id"]
    conv_res2 = bob_client.post(reverse("conversation-list"), {"recipient_id": alice.id}, format="json")
    assert conv_res2.status_code == 200
    assert conv_res2.json()["id"] == conv_id

    # Send message + check non-participant denied (404)
    msg_res = alice_client.post(
        reverse("conversation-messages", kwargs={"pk": conv_id}),
        {"body": "Top secret chat text"},
        format="json",
    )
    assert msg_res.status_code == 201
    assert eve_client.get(reverse("conversation-messages", kwargs={"pk": conv_id})).status_code == 404

    # Notification exists for Bob and does NOT leak private message body
    notif_res = bob_client.get(reverse("notification-list")).json()
    assert notif_res["count"] == 1
    assert "Top secret chat text" not in notif_res["results"][0]["summary"]
    assert bob_client.post(reverse("notification-read-all")).json()["updated"] == 1

    # Moderation report workflow hides offending post & records AuditEvent
    post = Post.objects.create(author=eve, body="Spam link here", audience=Post.Audience.PUBLIC)
    rep_res = alice_client.post(
        reverse("content-report-create"),
        {"target_type": "post", "target_id": post.id, "reason": "Spam content"},
        format="json",
    )
    assert rep_res.status_code == 201
    mod_client = APIClient()
    mod_client.force_authenticate(user=mod)
    resolve_res = mod_client.patch(
        reverse("admin-report-update", kwargs={"pk": rep_res.json()["id"]}),
        {"status": "resolved", "moderator_note": "Hidden as spam", "hide_target": True},
        format="json",
    )
    assert resolve_res.status_code == 200
    post.refresh_from_db()
    assert post.status == Post.Status.HIDDEN
    assert AuditEvent.objects.filter(target_id=str(post.id)).exists()


@pytest.mark.django_db(transaction=True)
@pytest.mark.asyncio
async def test_websocket_chat_authentication_persistence_and_broadcast():
    from asgiref.sync import sync_to_async
    from apps.messaging.models import Message
    from apps.messaging.services import get_or_create_direct_conversation

    alice = await sync_to_async(User.objects.create_user)(
        email="wsalice@example.com", username="wsalice", password="StrongPassword123!"
    )
    bob = await sync_to_async(User.objects.create_user)(
        email="wsbob@example.com", username="wsbob", password="StrongPassword123!"
    )
    eve = await sync_to_async(User.objects.create_user)(
        email="wseve@example.com", username="wseve", password="StrongPassword123!"
    )
    conv, _ = await sync_to_async(get_or_create_direct_conversation)(user=alice, recipient_id=bob.id)

    alice_token = str(AccessToken.for_user(alice))
    bob_token = str(AccessToken.for_user(bob))
    eve_token = str(AccessToken.for_user(eve))

    # Unauthenticated rejected
    unauth = WebsocketCommunicator(application, f"/ws/conversations/{conv.id}/")
    connected, code = await unauth.connect()
    assert not connected
    assert code == 4401
    await unauth.disconnect()

    # Non-participant rejected
    stranger_comm = WebsocketCommunicator(application, f"/ws/conversations/{conv.id}/?token={eve_token}")
    connected, code = await stranger_comm.connect()
    assert not connected
    assert code == 4403
    await stranger_comm.disconnect()

    # Participant Alice sends message and Bob receives persisted message.created event
    alice_comm = WebsocketCommunicator(application, f"/ws/conversations/{conv.id}/?token={alice_token}")
    bob_comm = WebsocketCommunicator(application, f"/ws/conversations/{conv.id}/?token={bob_token}")
    assert (await alice_comm.connect())[0] is True
    assert (await bob_comm.connect())[0] is True

    await alice_comm.send_json_to({"type": "message.send", "client_message_id": "cli-1", "body": "Hi Bob via WS!"})
    event_a = await alice_comm.receive_json_from()
    event_b = await bob_comm.receive_json_from()

    assert event_a["type"] == "message.created"
    assert event_a["message"]["body"] == "Hi Bob via WS!"
    assert event_b["message"]["body"] == "Hi Bob via WS!"
    assert await sync_to_async(Message.objects.filter(conversation=conv, body="Hi Bob via WS!").count)() == 1

    await alice_comm.disconnect()
    await bob_comm.disconnect()
