import os

from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP", "GIF"}
MAX_IMAGE_BYTES = 5 * 1024 * 1024

ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".webm"}
ALLOWED_VIDEO_CONTENT_TYPES = {"video/mp4", "video/webm"}
MAX_VIDEO_BYTES = 25 * 1024 * 1024


def validate_image_upload(file_obj) -> None:
    """Verify image upload extension, byte size, and actual image header via Pillow."""
    if file_obj.size > MAX_IMAGE_BYTES:
        raise ValidationError("Image size must not exceed 5 MB.")
    ext = os.path.splitext(getattr(file_obj, "name", ""))[1].lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValidationError("Unsupported image format. Allowed: JPG, PNG, WebP, GIF.")
    pos = file_obj.tell()
    try:
        file_obj.seek(0)
        with Image.open(file_obj) as img:
            img.verify()
            if img.format not in ALLOWED_IMAGE_FORMATS:
                raise ValidationError("Image content does not match an allowed format.")
    except (UnidentifiedImageError, OSError) as exc:
        raise ValidationError("Uploaded file is not a valid image.") from exc
    finally:
        file_obj.seek(pos)


def validate_post_media_upload(file_obj) -> str:
    """Validate uploaded post media and return canonical media_type ('image' or 'video')."""
    ext = os.path.splitext(getattr(file_obj, "name", ""))[1].lower()
    content_type = getattr(file_obj, "content_type", "").lower()
    if ext in ALLOWED_VIDEO_EXTENSIONS or content_type in ALLOWED_VIDEO_CONTENT_TYPES:
        if file_obj.size > MAX_VIDEO_BYTES:
            raise ValidationError("Video size must not exceed 25 MB.")
        if ext not in ALLOWED_VIDEO_EXTENSIONS:
            raise ValidationError("Unsupported video extension. Allowed: MP4, WebM.")
        return "video"
    validate_image_upload(file_obj)
    return "image"
