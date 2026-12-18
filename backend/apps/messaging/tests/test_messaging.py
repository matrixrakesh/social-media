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
    origin_headers = [(b"origin", b"http://localhost")]

    # Issue single-use WS ticket for Alice via REST
    api_alice = APIClient()
    api_alice.force_authenticate(user=alice)
    ticket_res = await sync_to_async(api_alice.post)(reverse("auth-ws-ticket"))
    assert ticket_res.status_code == 200
    alice_ticket = ticket_res.json()["ticket"]

    # Disallowed origin rejected by AllowedHostsOriginValidator
    bad_origin = WebsocketCommunicator(
        application,
        f"/ws/conversations/{conv.id}/",
        headers=[(b"origin", b"https://evil.example.com"), (b"authorization", f"Bearer {alice_token}".encode())],
    )
    connected, _ = await bad_origin.connect()
    assert not connected
    await bad_origin.disconnect()

    # Unauthenticated rejected
    unauth = WebsocketCommunicator(application, f"/ws/conversations/{conv.id}/", headers=origin_headers)
    connected, code = await unauth.connect()
    assert not connected
    assert code == 4401
    await unauth.disconnect()

    # Query-string ?token= rejected (no JWTs in URL)
    qs_comm = WebsocketCommunicator(
        application, f"/ws/conversations/{conv.id}/?token={alice_token}", headers=origin_headers
    )
    connected, code = await qs_comm.connect()
    assert not connected
    assert code == 4401
    await qs_comm.disconnect()

    # Non-participant rejected
    stranger_comm = WebsocketCommunicator(
        application,
        f"/ws/conversations/{conv.id}/",
        headers=[*origin_headers, (b"authorization", f"Bearer {eve_token}".encode())],
    )
    connected, code = await stranger_comm.connect()
    assert not connected
    assert code == 4403
    await stranger_comm.disconnect()

    # Participant Alice connects via single-use subprotocol ticket and Bob via Bearer header
    alice_comm = WebsocketCommunicator(
        application,
        f"/ws/conversations/{conv.id}/",
        headers=origin_headers,
        subprotocols=["pulsecircle.v1", f"ticket.{alice_ticket}"],
    )
    bob_comm = WebsocketCommunicator(
        application,
        f"/ws/conversations/{conv.id}/",
        headers=[*origin_headers, (b"authorization", f"Bearer {bob_token}".encode())],
    )
    assert (await alice_comm.connect())[0] is True
    assert (await bob_comm.connect())[0] is True

    # Ticket cannot be replayed
    replay_comm = WebsocketCommunicator(
        application,
        f"/ws/conversations/{conv.id}/",
        headers=origin_headers,
        subprotocols=["pulsecircle.v1", f"ticket.{alice_ticket}"],
    )
    replay_connected, replay_code = await replay_comm.connect()
    assert not replay_connected
    assert replay_code == 4401
    await replay_comm.disconnect()

    await alice_comm.send_json_to({"type": "message.send", "client_message_id": "cli-1", "body": "Hi Bob via WS!"})
    event_a = await alice_comm.receive_json_from()
    event_b = await bob_comm.receive_json_from()

    assert event_a["type"] == "message.created"
    assert event_a["message"]["body"] == "Hi Bob via WS!"
    assert event_b["message"]["body"] == "Hi Bob via WS!"
    assert await sync_to_async(Message.objects.filter(conversation=conv, body="Hi Bob via WS!").count)() == 1

    await alice_comm.disconnect()
    await bob_comm.disconnect()

    # Blocking participant rejects subsequent WS connection with 4403
    from apps.friendships.services import block_user

    await sync_to_async(block_user)(blocker=alice, target_user_id=bob.id)
    blocked_comm = WebsocketCommunicator(
        application,
        f"/ws/conversations/{conv.id}/",
        headers=[*origin_headers, (b"authorization", f"Bearer {bob_token}".encode())],
    )
    connected, code = await blocked_comm.connect()
    assert not connected
    assert code == 4403
    await blocked_comm.disconnect()


@pytest.mark.django_db
def test_notifications_ownership_and_message_pagination():
    from apps.notifications.services import create_notification

    u1 = User.objects.create_user(email="n1@example.com", username="n1_user", password="StrongPassword123!")
    u2 = User.objects.create_user(email="n2@example.com", username="n2_user", password="StrongPassword123!")
    notif = create_notification(
        recipient=u1,
        actor=u2,
        notification_type="reaction",
        target_type="post",
        target_id=1,
        summary="@n2_user reacted to your post.",
    )
    c1 = APIClient()
    c1.force_authenticate(user=u1)
    c2 = APIClient()
    c2.force_authenticate(user=u2)

    # Another user cannot mark u1's notification read
    assert c2.post(reverse("notification-mark-read", kwargs={"pk": notif.id})).status_code == 404
    assert c1.post(reverse("notification-mark-read", kwargs={"pk": notif.id})).status_code == 200

    # Paginated conversation messages
    conv = c1.post(reverse("conversation-list"), {"recipient_id": u2.id}, format="json").json()
    for i in range(5):
        c1.post(reverse("conversation-messages", kwargs={"pk": conv["id"]}), {"body": f"Msg {i}"}, format="json")
    page1 = c2.get(reverse("conversation-messages", kwargs={"pk": conv["id"]}), {"page_size": 2})
    assert page1.status_code == 200
    assert page1.json()["count"] == 5
    assert len(page1.json()["results"]) == 2
