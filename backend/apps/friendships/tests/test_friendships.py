from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.urls import reverse
import pytest
from rest_framework.test import APIClient

from apps.friendships.models import Friendship
from apps.friendships.services import are_friends

User = get_user_model()


@pytest.mark.django_db
def test_friend_request_lifecycle_constraints_and_blocking():
    alice = User.objects.create_user(email="alice@example.com", username="alice", password="StrongPassword123!")
    bob = User.objects.create_user(email="bob@example.com", username="bob", password="StrongPassword123!")
    claire = User.objects.create_user(email="claire@example.com", username="claire", password="StrongPassword123!")

    # DB CheckConstraint prevents invalid Friendship order (user_low >= user_high)
    high, low = max(alice.id, bob.id), min(alice.id, bob.id)
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            Friendship.objects.create(user_low_id=high, user_high_id=low)

    alice_client = APIClient()
    alice_client.force_authenticate(user=alice)
    bob_client = APIClient()
    bob_client.force_authenticate(user=bob)
    claire_client = APIClient()
    claire_client.force_authenticate(user=claire)

    # Send friend request
    fr_res = alice_client.post(reverse("friend-request-list"), {"receiver_id": bob.id}, format="json")
    assert fr_res.status_code == 201
    fr_id = fr_res.json()["id"]

    # Third party or sender cannot accept
    assert claire_client.post(reverse("friend-request-accept", kwargs={"pk": fr_id})).status_code == 403
    assert alice_client.post(reverse("friend-request-accept", kwargs={"pk": fr_id})).status_code == 403

    # Suggestions exclude pending sent and received friend requests
    alice_suggestions = [u["id"] for u in alice_client.get(reverse("friend-suggestions")).data["results"]]
    bob_suggestions = [u["id"] for u in bob_client.get(reverse("friend-suggestions")).data["results"]]
    assert bob.id not in alice_suggestions
    assert alice.id not in bob_suggestions

    # Bob accepts
    acc_res = bob_client.post(reverse("friend-request-accept", kwargs={"pk": fr_id}))
    assert acc_res.status_code == 200
    assert are_friends(alice.id, bob.id) is True

    # Follow & Block cleans up friendship and blocks new requests
    assert alice_client.post(reverse("user-follow", kwargs={"user_id": bob.id})).status_code == 200
    assert alice_client.post(reverse("user-block", kwargs={"user_id": bob.id})).status_code == 200
    assert are_friends(alice.id, bob.id) is False
    assert bob_client.post(reverse("friend-request-list"), {"receiver_id": alice.id}, format="json").status_code == 403

    # Unblock restores ability to send/cancel/reject friend requests
    assert alice_client.delete(reverse("user-block", kwargs={"user_id": bob.id})).status_code == 204
    fr2 = bob_client.post(reverse("friend-request-list"), {"receiver_id": alice.id}, format="json")
    assert fr2.status_code == 201
    # Duplicate request denied cleanly with 409
    assert bob_client.post(reverse("friend-request-list"), {"receiver_id": alice.id}, format="json").status_code == 409
    # Sender cancels, then sends again and receiver rejects
    assert bob_client.post(reverse("friend-request-cancel", kwargs={"pk": fr2.json()["id"]})).status_code == 200
    fr3 = bob_client.post(reverse("friend-request-list"), {"receiver_id": alice.id}, format="json")
    assert fr3.status_code == 201
    assert alice_client.post(reverse("friend-request-reject", kwargs={"pk": fr3.json()["id"]})).status_code == 200
