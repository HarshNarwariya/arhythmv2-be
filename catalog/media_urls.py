from __future__ import annotations

from urllib.parse import unquote

from django.conf import settings


def catalog_media_url(stored_path: str | None) -> str:
    """Resolve a DB-stored (often URL-encoded) relative path to a public CDN URL."""
    if not stored_path:
        return ""
    path = unquote(stored_path).lstrip("/")
    base = settings.CATALOG_MEDIA_BASE_URL.rstrip("/")
    return f"{base}/{path}"