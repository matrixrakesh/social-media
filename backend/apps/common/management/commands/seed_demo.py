from io import BytesIO
import os

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from PIL import Image, ImageDraw

from apps.comments.models import Comment
from apps.common.models import ContentReport
from apps.friendships.models import Follow, FriendRequest, Friendship
from apps.friendships.services import canonical_pair
from apps.messaging.services import get_or_create_direct_conversation, send_message
from apps.notifications.services import create_notification
from apps.posts.models import Post, PostMedia, SharedPost
from apps.profiles.avatars import ensure_user_dummy_pictures
from apps.reactions.models import Reaction

User = get_user_model()


def _make_sample_png(filename: str, bg_color: tuple[int, int, int], accent: tuple[int, int, int], size=(640, 360)) -> ContentFile:
    img = Image.new("RGB", size, color=bg_color)
    draw = ImageDraw.Draw(img)
    w, h = size
    draw.ellipse([w // 6, h // 6, w * 5 // 6, h * 5 // 6], fill=accent)
    draw.rectangle([w // 3, h // 3, w * 2 // 3, h * 2 // 3], outline=(255, 255, 255), width=6)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return ContentFile(buf.getvalue(), name=filename)


class Command(BaseCommand):
    help = "Populate rich synthetic demo data for the PulseCircle social media platform."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force-prod",
            action="store_true",
            help="Allow running seed_demo even when DEBUG=False (not recommended on live data).",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG and not options["force_prod"]:
            raise CommandError("Refusing to run seed_demo while DEBUG=False. Pass --force-prod only intentionally.")

        demo_password = os.environ.get("SEED_DEMO_PASSWORD", "DemoPass123!")
        admin_password = os.environ.get("SEED_ADMIN_PASSWORD", "ModPass123!")
        seed_users = [
            {
                "email": "alice@pulsecircle.local",
                "username": "alice",
                "password": demo_password,
                "display_name": "Alice Rivera",
                "bio": "Product designer exploring photography, coffee shops, and open-source UI tools.",
                "location": "Austin, TX",
                "website": "https://alice.example.com",
                "avatar_colors": ((15, 118, 110), (153, 246, 228)),
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "email": "bob@pulsecircle.local",
                "username": "bob",
                "password": demo_password,
                "display_name": "Bob Chen",
                "bio": "Backend engineer building resilient systems with Python, Django, and PostgreSQL.",
                "location": "Seattle, WA",
                "website": "https://bob.example.com",
                "avatar_colors": ((30, 64, 175), (147, 197, 253)),
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "email": "claire@pulsecircle.local",
                "username": "claire",
                "password": admin_password,
                "display_name": "Claire Patel (Admin)",
                "bio": "Community moderator and platform admin keeping PulseCircle welcoming.",
                "location": "Chicago, IL",
                "website": "",
                "avatar_colors": ((109, 40, 217), (221, 214, 254)),
                "is_staff": True,
                "is_superuser": True,
            },
            {
                "email": "david@pulsecircle.local",
                "username": "david",
                "password": demo_password,
                "display_name": "David Morales",
                "bio": "Weekend runner, cycling commuter, and amateur sourdough baker.",
                "location": "Denver, CO",
                "website": "",
                "avatar_colors": ((180, 83, 9), (253, 230, 138)),
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "email": "emma@pulsecircle.local",
                "username": "emma",
                "password": demo_password,
                "display_name": "Emma Lindqvist",
                "bio": "Frontend developer crafting accessible React interfaces and CSS art.",
                "location": "Boston, MA",
                "website": "https://emma.example.com",
                "avatar_colors": ((190, 24, 93), (251, 207, 232)),
                "is_staff": False,
                "is_superuser": False,
            },
            {
                "email": "frank@pulsecircle.local",
                "username": "frank",
                "password": demo_password,
                "display_name": "Frank Okafor",
                "bio": "Data visualization enthusiast sharing charts, city walks, and book notes.",
                "location": "New York, NY",
                "website": "",
                "avatar_colors": ((4, 120, 87), (167, 243, 208)),
                "is_staff": False,
                "is_superuser": False,
            },
        ]

        users_by_name = {}
        for spec in seed_users:
            user, _ = User.objects.get_or_create(
                email=spec["email"],
                defaults={
                    "username": spec["username"],
                    "is_email_verified": True,
                    "is_staff": spec["is_staff"],
                    "is_superuser": spec["is_superuser"],
                },
            )
            user.is_staff = spec["is_staff"]
            user.is_superuser = spec["is_superuser"]
            user.is_email_verified = True
            user.set_password(spec["password"])
            user.save()

            profile = user.profile
            profile.display_name = spec["display_name"]
            profile.bio = spec["bio"]
            profile.location = spec["location"]
            profile.website = spec["website"]
            profile.save()
            refresh_seeded_avatar = not profile.avatar or f"avatar_{spec['username']}" in profile.avatar.name
            ensure_user_dummy_pictures(profile, overwrite=refresh_seeded_avatar)
            users_by_name[spec["username"]] = user

        alice = users_by_name["alice"]
        bob = users_by_name["bob"]
        claire = users_by_name["claire"]
        david = users_by_name["david"]
        emma = users_by_name["emma"]
        frank = users_by_name["frank"]

        # Friendships & follows
        for u1, u2 in [(alice, bob), (alice, claire), (bob, david)]:
            low, high = canonical_pair(u1.id, u2.id)
            Friendship.objects.get_or_create(user_low_id=low, user_high_id=high)

        Follow.objects.get_or_create(follower=alice, followed=emma)
        Follow.objects.get_or_create(follower=bob, followed=alice)

        # Pending incoming friend requests for Alice (so UI immediately shows requests to accept/reject)
        for requester in (david, emma):
            if not FriendRequest.objects.filter(sender=requester, receiver=alice, status=FriendRequest.Status.PENDING).exists():
                fr = FriendRequest.objects.create(sender=requester, receiver=alice)
                create_notification(
                    recipient=alice,
                    actor=requester,
                    notification_type="friend_request",
                    target_type="friend_request",
                    target_id=fr.id,
                    summary=f"@{requester.username} sent you a friend request.",
                )

        # Posts with varied audiences and sample image media
        sample_posts = [
            {
                "author": alice,
                "body": "Welcome to PulseCircle! Excited to share design notes, city coffee spots, and weekend hikes here.",
                "audience": Post.Audience.PUBLIC,
                "image": ("hike_sunset.png", (15, 118, 110), (245, 158, 11)),
            },
            {
                "author": bob,
                "body": "Friends-only update: tuning PostgreSQL composite indexes cut our news feed latency significantly today.",
                "audience": Post.Audience.FRIENDS,
                "image": None,
            },
            {
                "author": emma,
                "body": "Just shipped a clean keyboard-accessible dialog component in React 18 — zero extra bundle bloat!",
                "audience": Post.Audience.PUBLIC,
                "image": ("ui_preview.png", (67, 56, 202), (199, 210, 254)),
            },
            {
                "author": claire,
                "body": "Community tip: Visit Profile -> Privacy Settings anytime to control who sees your posts and profile details.",
                "audience": Post.Audience.PUBLIC,
                "image": None,
            },
            {
                "author": frank,
                "body": "Weekend city walk across Brooklyn Bridge — crisp autumn air and great espresso near the park.",
                "audience": Post.Audience.PUBLIC,
                "image": ("bridge_walk.png", (17, 24, 39), (56, 189, 248)),
            },
        ]

        created_posts = []
        for item in sample_posts:
            post, was_created = Post.objects.get_or_create(
                author=item["author"],
                body=item["body"],
                defaults={"audience": item["audience"]},
            )
            if item["image"] and not post.media.exists():
                fname, bg, fg = item["image"]
                media_file = _make_sample_png(fname, bg, fg)
                PostMedia.objects.create(
                    post=post,
                    file=media_file,
                    media_type=PostMedia.MediaType.IMAGE,
                    size_bytes=media_file.size,
                )
            created_posts.append((post, was_created))

        first_post = created_posts[0][0]
        third_post = created_posts[2][0]

        # Shared post if none exist yet
        if not SharedPost.objects.exists():
            share_wrapper = Post.objects.create(
                author=bob,
                body="Worth reading — really clean React accessibility breakdown from Emma!",
                audience=Post.Audience.FRIENDS,
            )
            SharedPost.objects.create(
                post=share_wrapper,
                sharer=bob,
                original_post=third_post,
                caption="Worth reading — really clean React accessibility breakdown from Emma!",
            )

        # Reactions & comments
        Reaction.objects.get_or_create(post=first_post, user=bob, defaults={"reaction_type": "love"})
        Reaction.objects.get_or_create(post=first_post, user=claire, defaults={"reaction_type": "like"})
        Reaction.objects.get_or_create(post=first_post, user=emma, defaults={"reaction_type": "care"})
        Reaction.objects.get_or_create(post=third_post, user=alice, defaults={"reaction_type": "wow"})

        if not Comment.objects.filter(post=first_post).exists():
            c1 = Comment.objects.create(
                post=first_post,
                author=bob,
                body="Looking forward to seeing your weekend trail photos!",
            )
            Comment.objects.create(
                post=first_post,
                author=alice,
                parent=c1,
                body="Thanks Bob — sharing the Greenbelt loop photos right after Saturday!",
            )
            Comment.objects.create(
                post=first_post,
                author=emma,
                body="Love the color palette on this new circle!",
            )

        # Direct conversations & sample messages
        conv_ab, _ = get_or_create_direct_conversation(user=alice, recipient_id=bob.id)
        if not conv_ab.messages.exists():
            send_message(sender=alice, conversation_id=conv_ab.id, body="Hey Bob! Ready for the Friday architecture sync?")
            send_message(sender=bob, conversation_id=conv_ab.id, body="Yes! Just wrapped PostgreSQL feed indexing benchmarks.")

        conv_ac, _ = get_or_create_direct_conversation(user=alice, recipient_id=claire.id)
        if not conv_ac.messages.exists():
            send_message(sender=claire, conversation_id=conv_ac.id, body="Hi Alice, let me know if you want to pin any welcome announcements.")

        # Ensure sample moderation report exists for Claire's admin review queue
        if not ContentReport.objects.exists():
            ContentReport.objects.create(
                reporter=bob,
                target_type=ContentReport.TargetType.POST,
                target_id=third_post.id,
                reason="Sample test report for moderator review workflow.",
                status=ContentReport.Status.OPEN,
            )

        # Backfill dummy pictures for any non-seeded users missing avatars or cover images
        for existing_user in User.objects.select_related("profile").exclude(id__in=[u.id for u in users_by_name.values()]):
            if hasattr(existing_user, "profile"):
                ensure_user_dummy_pictures(existing_user.profile)

        self.stdout.write(
            self.style.SUCCESS(
                "Seeded synthetic PulseCircle sample data (6 users, friendships, requests, posts, media, comments, reactions, chats, notifications)."
            )
        )
