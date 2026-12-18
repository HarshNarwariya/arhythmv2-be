from __future__ import annotations

import re
from io import BytesIO

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import UploadedFile
from PIL import Image, UnidentifiedImageError

from catalog.github_storage import GitHubStorageError, upload_file

IMAGE_EXTENSIONS = {"jpg", "jpeg", "png"}
AUDIO_EXTENSIONS = {"mp3"}

THUMBNAIL_SIZES = ((300, 300), (1200, 1200))


def validate_image_upload(uploaded_file: UploadedFile, *, max_bytes: int) -> Image.Image:
    if uploaded_file.size > max_bytes:
        raise ValidationError(
            f"Image is too large (max {max_bytes // (1024 * 1024)} MB)."
        )
    extension = _extension(uploaded_file.name)
    if extension not in IMAGE_EXTENSIONS:
        raise ValidationError("Allowed image types: JPG, JPEG, PNG.")
    try:
        image = Image.open(uploaded_file)
        image.load()
    except (UnidentifiedImageError, OSError) as exc:
        raise ValidationError("Uploaded file is not a valid image.") from exc
    finally:
        if hasattr(uploaded_file, "seek"):
            uploaded_file.seek(0)

    if image.width != image.height:
        raise ValidationError("Image must have a 1:1 aspect ratio.")
    if image.width < 300:
        raise ValidationError("Image must be at least 300×300 pixels.")
    return image


def validate_mp3_upload(uploaded_file: UploadedFile, *, max_bytes: int) -> bytes:
    if uploaded_file.size > max_bytes:
        raise ValidationError(
            f"Audio file is too large (max {max_bytes // (1024 * 1024)} MB)."
        )
    extension = _extension(uploaded_file.name)
    if extension not in AUDIO_EXTENSIONS:
        raise ValidationError("Only MP3 files are allowed.")
    content = uploaded_file.read()
    if not content.startswith(b"ID3") and not _looks_like_mp3_frame(content):
        raise ValidationError("File does not appear to be a valid MP3.")
    return content


def upload_square_thumbnails(
    *,
    image: Image.Image,
    path_prefix: str,
    filename: str,
    commit_label: str,
) -> tuple[str, str]:
    """Upload 300 and 1200 thumbnails; return URL-encoded relative paths for model fields."""
    from urllib.parse import quote

    paths: dict[int, str] = {}
    for width, height in THUMBNAIL_SIZES:
        resized = image.copy()
        resized = resized.resize((width, height), Image.Resampling.LANCZOS)
        buffer = BytesIO()
        resized.save(buffer, format="PNG")
        relative_path = f"{path_prefix}/{width}x{height}/{filename}"
        try:
            upload_file(
                relative_path,
                buffer.getvalue(),
                f"{commit_label} ({width}x{height})",
            )
        except GitHubStorageError as exc:
            raise ValidationError(str(exc)) from exc
        paths[width] = quote(relative_path)

    return paths[300], paths[1200]


def upload_mp3(*, content: bytes, relative_path: str, commit_label: str) -> str:
    from urllib.parse import quote

    try:
        upload_file(relative_path, content, commit_label)
    except GitHubStorageError as exc:
        raise ValidationError(str(exc)) from exc
    return quote(relative_path)


def mp3_duration_seconds(content: bytes) -> float | None:
    try:
        from mutagen.mp3 import MP3
    except ImportError:
        return None
    try:
        audio = MP3(BytesIO(content))
        length = audio.info.length
        if length and length > 0:
            return float(length)
    except Exception:
        return None
    return None


def safe_media_filename(text: str, *, suffix: str) -> str:
    cleaned = re.sub(r'[<>:"/\\|?*\n\r\t]', "", text).strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    if not cleaned:
        raise ValidationError("Name is required to build a storage path.")
    return f"{cleaned}{suffix}"


def _extension(filename: str) -> str:
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[-1].lower()


def _looks_like_mp3_frame(content: bytes) -> bool:
    if len(content) < 2:
        return False
    return content[0] == 0xFF and (content[1] & 0xE0) == 0xE0