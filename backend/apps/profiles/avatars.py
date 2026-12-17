from __future__ import annotations

from hashlib import sha256
from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageDraw

# (bg_top, bg_bottom, backdrop_ring, portrait_fill, accent_fill)
AVATAR_PALETTES: list[tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]] = [
    ((15, 118, 110), (20, 184, 166), (153, 246, 228), (240, 253, 250), (13, 148, 136)),
    ((30, 64, 175), (59, 130, 246), (147, 197, 253), (239, 246, 255), (37, 99, 235)),
    ((109, 40, 217), (168, 85, 247), (221, 214, 254), (245, 243, 255), (124, 58, 237)),
    ((180, 83, 9), (245, 158, 11), (253, 230, 138), (255, 251, 235), (217, 119, 6)),
    ((190, 24, 93), (244, 63, 94), (251, 207, 232), (255, 241, 242), (225, 29, 72)),
    ((4, 120, 87), (16, 185, 129), (167, 243, 208), (236, 253, 245), (5, 150, 105)),
    ((67, 56, 202), (99, 102, 241), (199, 210, 254), (238, 242, 255), (79, 70, 229)),
    ((14, 116, 144), (6, 182, 212), (165, 243, 252), (236, 254, 255), (8, 145, 178)),
]

NAMED_PALETTE_INDEX = {
    "alice": 0,
    "bob": 1,
    "claire": 2,
    "david": 3,
    "emma": 4,
    "frank": 5,
}


def _lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def palette_for_username(username: str):
    """Return a deterministic harmonious color palette for a username."""
    key = (username or "user").strip().lower()
    if key in NAMED_PALETTE_INDEX:
        return AVATAR_PALETTES[NAMED_PALETTE_INDEX[key]]
    digest = int.from_bytes(sha256(key.encode("utf-8")).digest()[:4], "big")
    return AVATAR_PALETTES[digest % len(AVATAR_PALETTES)]


def make_dummy_avatar_png(username: str, size: int = 240) -> ContentFile:
    """Generate a smooth antialiased dummy portrait avatar PNG for a user."""
    scale = 2
    s = size * scale
    bg_top, bg_bottom, ring_color, portrait_fill, accent_fill = palette_for_username(username)

    img = Image.new("RGB", (s, s), bg_top)
    draw = ImageDraw.Draw(img)
    for y in range(s):
        draw.line([(0, y), (s, y)], fill=_lerp_color(bg_top, bg_bottom, y / max(1, s - 1)))

    # Soft decorative halo & ring
    pad = int(s * 0.08)
    draw.ellipse([pad, pad, s - pad, s - pad], outline=ring_color, width=max(4, s // 40))

    # Stylized person shoulders & head silhouette
    head_r = int(s * 0.175)
    cx = s // 2
    head_cy = int(s * 0.39)
    draw.ellipse(
        [cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r],
        fill=portrait_fill,
    )

    body_w = int(s * 0.62)
    body_h = int(s * 0.44)
    body_top = int(s * 0.62)
    draw.ellipse(
        [cx - body_w // 2, body_top, cx + body_w // 2, body_top + body_h * 2],
        fill=portrait_fill,
    )

    # Subtle collar accent so the portrait reads crisply at small sizes
    collar_w = int(s * 0.22)
    collar_h = int(s * 0.09)
    draw.polygon(
        [
            (cx - collar_w // 2, body_top + int(s * 0.015)),
            (cx + collar_w // 2, body_top + int(s * 0.015)),
            (cx, body_top + collar_h),
        ],
        fill=accent_fill,
    )

    final_img = img.resize((size, size), Image.Resampling.LANCZOS)
    buf = BytesIO()
    final_img.save(buf, format="PNG")
    safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in (username or "user").lower())
    return ContentFile(buf.getvalue(), name=f"avatar_{safe_name}.png")


def make_dummy_cover_png(username: str, width: int = 1200, height: int = 380) -> ContentFile:
    """Generate a layered gradient cover banner PNG for a user's profile."""
    bg_top, bg_bottom, ring_color, _portrait_fill, accent_fill = palette_for_username(username)
    img = Image.new("RGB", (width, height), bg_top)
    draw = ImageDraw.Draw(img)

    for x in range(width):
        draw.line([(x, 0), (x, height)], fill=_lerp_color(bg_top, bg_bottom, x / max(1, width - 1)))

    # Soft geometric circles for visual depth
    draw.ellipse([int(width * 0.62), -int(height * 0.45), int(width * 1.05), int(height * 1.1)], fill=accent_fill)
    draw.ellipse([int(width * 0.72), int(height * 0.15), int(width * 1.02), int(height * 1.35)], outline=ring_color, width=6)
    draw.ellipse([-int(width * 0.1), int(height * 0.35), int(width * 0.32), int(height * 1.55)], outline=ring_color, width=5)

    buf = BytesIO()
    img.save(buf, format="PNG")
    safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in (username or "user").lower())
    return ContentFile(buf.getvalue(), name=f"cover_{safe_name}.png")


def ensure_user_dummy_pictures(profile, overwrite: bool = False) -> bool:
    """Populate missing avatar and cover_image on a UserProfile with dummy PNGs."""
    update_fields: list[str] = []
    username = profile.user.username

    if overwrite or not profile.avatar:
        avatar_file = make_dummy_avatar_png(username)
        profile.avatar.save(avatar_file.name, avatar_file, save=False)
        update_fields.append("avatar")

    if overwrite or not profile.cover_image:
        cover_file = make_dummy_cover_png(username)
        profile.cover_image.save(cover_file.name, cover_file, save=False)
        update_fields.append("cover_image")

    if update_fields:
        profile.save(update_fields=[*update_fields, "updated_at"])
        return True
    return False
