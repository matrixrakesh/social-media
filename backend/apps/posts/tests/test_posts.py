from django.contrib.auth import get_user_model
from django.urls import reverse
import pytest
from rest_framework.test import APIClient

from apps.friendships.models import Friendship
from apps.friendships.services import block_user, canonical_pair

User = get_user_model()


@pytest.mark.django_db
def test_posts_audience_share_reactions_comments_feed_and_search():
    alice = User.objects.create_user(email="alice@example.com", username="alice", password="StrongPassword123!")
    bob = User.objects.create_user(email="bob@example.com", username="bob", password="StrongPassword123!")
    stranger = User.objects.create_user(email="stranger@example.com", username="stranger", password="StrongPassword123!")

    low, high = canonical_pair(alice.id, bob.id)
    Friendship.objects.create(user_low_id=low, user_high_id=high)

    alice_client = APIClient()
    alice_client.force_authenticate(user=alice)
    bob_client = APIClient()
    bob_client.force_authenticate(user=bob)
    stranger_client = APIClient()
    stranger_client.force_authenticate(user=stranger)

    # Create public, friends-only, and private posts
    p_pub = alice_client.post(reverse("post-list-create"), {"body": "Public sunset photo", "audience": "public"}, format="json").json()
    p_frd = alice_client.post(reverse("post-list-create"), {"body": "Secret friends hangout", "audience": "friends"}, format="json").json()
    p_prv = alice_client.post(reverse("post-list-create"), {"body": "Private diary note", "audience": "private"}, format="json").json()

    # Stranger only sees public post
    assert stranger_client.get(reverse("post-detail", kwargs={"pk": p_pub["id"]})).status_code == 200
    assert stranger_client.get(reverse("post-detail", kwargs={"pk": p_frd["id"]})).status_code == 404
    assert stranger_client.get(reverse("post-detail", kwargs={"pk": p_prv["id"]})).status_code == 404

    # Bob sees public and friends posts on /feed/, not private
    feed_bodies = [item["body"] for item in bob_client.get(reverse("news-feed")).json()["results"]]
    assert "Public sunset photo" in feed_bodies
    assert "Secret friends hangout" in feed_bodies
    assert "Private diary note" not in feed_bodies

    # Reaction upsert keeps single reaction record
    assert bob_client.put(reverse("post-reaction", kwargs={"post_id": p_pub["id"]}), {"reaction_type": "like"}, format="json").status_code == 200
    assert bob_client.put(reverse("post-reaction", kwargs={"post_id": p_pub["id"]}), {"reaction_type": "love"}, format="json").status_code == 200
    detail = bob_client.get(reverse("post-detail", kwargs={"pk": p_pub["id"]})).json()
    assert detail["reaction_count"] == 1
    assert detail["viewer_reaction"] == "love"

    # Comment + 1-level reply allowed, 2-level reply rejected
    c1 = bob_client.post(reverse("post-comment-list", kwargs={"post_id": p_pub["id"]}), {"body": "Nice!"}, format="json")
    assert c1.status_code == 201
    r1 = alice_client.post(
        reverse("post-comment-list", kwargs={"post_id": p_pub["id"]}),
        {"body": "Thanks!", "parent_id": c1.json()["id"]},
        format="json",
    )
    assert r1.status_code == 201
    r2 = bob_client.post(
        reverse("post-comment-list", kwargs={"post_id": p_pub["id"]}),
        {"body": "Nested too deep", "parent_id": r1.json()["id"]},
        format="json",
    )
    assert r2.status_code == 400

    # Share friends post preserves original post visibility against stranger
    share_res = bob_client.post(
        reverse("post-share", kwargs={"pk": p_frd["id"]}),
        {"caption": "Fun night!", "audience": "public"},
        format="json",
    )
    assert share_res.status_code == 201
    assert stranger_client.get(reverse("post-detail", kwargs={"pk": share_res.json()["id"]})).status_code == 404

    # Search excludes unauthorized posts & blocked users
    search_stranger = stranger_client.get(reverse("search-posts"), {"q": "Secret"}).json()["results"]
    assert search_stranger == []
    block_user(blocker=alice, target_user_id=bob.id)
    assert bob_client.get(reverse("search-users"), {"q": "alice"}).json()["results"] == []
