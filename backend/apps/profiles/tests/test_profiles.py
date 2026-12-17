from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from PIL import Image
import pytest
from rest_framework.test import APIClient

from apps.friendships.services import block_user, canonical_pair
from apps.friendships.models import Friendship
from apps.profiles.avatars import ensure_user_dummy_pictures

User = get_user_model()


def _make_png(name="avatar.png"):
    buf = BytesIO()
    Image.new("RGB", (32, 32), color="navy").save(buf, format="PNG")
    buf.seek(0)
    return SimpleUploadedFile(name, buf.read(), content_type="image/png")


@pytest.mark.django_db
def test_profile_privacy_upload_and_block_isolation(tmp_path, settings):
    settings.MEDIA_ROOT = tmp_path
    alice = User.objects.create_user(email="alice@example.com", username="alice", password="StrongPassword123!")
    bob = User.objects.create_user(email="bob@example.com", username="bob", password="StrongPassword123!")
    stranger = User.objects.create_user(email="stranger@example.com", username="stranger", password="StrongPassword123!")

    low, high = canonical_pair(alice.id, bob.id)
    Friendship.objects.create(user_low_id=low, user_high_id=high)

    client = APIClient()
    client.force_authenticate(user=alice)

    # Update profile and upload valid PNG avatar
    res = client.patch(
        reverse("profile-me"),
        {"display_name": "Alice R.", "bio": "Photographer", "avatar": _make_png()},
        format="multipart",
    )
    assert res.status_code == 200
    assert res.json()["display_name"] == "Alice R."

    # Invalid text file rejected cleanly
    bad_file = SimpleUploadedFile("bad.txt", b"not-an-image", content_type="text/plain")
    assert client.patch(reverse("profile-me"), {"avatar": bad_file}, format="multipart").status_code == 400

    # Restrict profile to friends only
    priv_res = client.patch(
        reverse("profile-privacy"),
        {"profile_visibility": "friends", "default_post_audience": "friends"},
        format="json",
    )
    assert priv_res.status_code == 200

    # Stranger receives 403, friend receives 200
    stranger_client = APIClient()
    stranger_client.force_authenticate(user=stranger)
    assert stranger_client.get(reverse("profile-detail", kwargs={"user_id": alice.id})).status_code == 403

    bob_client = APIClient()
    bob_client.force_authenticate(user=bob)
    bob_res = bob_client.get(reverse("profile-detail", kwargs={"user_id": alice.id}))
    assert bob_res.status_code == 200
    assert bob_res.json()["relationship"]["is_friend"] is True

    # Blocking hides profile with 404
    block_user(blocker=alice, target_user_id=bob.id)
    assert bob_client.get(reverse("profile-detail", kwargs={"user_id": alice.id})).status_code == 404

    # Dummy avatar and cover helper populates missing images without overwriting custom uploads
    stranger_profile = stranger.profile
    assert ensure_user_dummy_pictures(stranger_profile) is True
    assert bool(stranger_profile.avatar) is True
    assert bool(stranger_profile.cover_image) is True
    assert ensure_user_dummy_pictures(stranger_profile) is False
