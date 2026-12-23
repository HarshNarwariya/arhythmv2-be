from __future__ import annotations

import math

from django.db.models import QuerySet
from rest_framework.request import Request

HYAKUTAKE_MEDIA_DEFAULT_PAGE_SIZE = 12
HYAKUTAKE_MEDIA_MAX_PAGE_SIZE = 48


def parse_hyakutake_page(request: Request) -> int:
    try:
        page = int(request.query_params.get("page", "1"))
    except (TypeError, ValueError):
        page = 1
    return max(1, page)


def parse_hyakutake_page_size(request: Request) -> int:
    try:
        page_size = int(
            request.query_params.get("page_size", str(HYAKUTAKE_MEDIA_DEFAULT_PAGE_SIZE)),
        )
    except (TypeError, ValueError):
        page_size = HYAKUTAKE_MEDIA_DEFAULT_PAGE_SIZE
    return max(1, min(page_size, HYAKUTAKE_MEDIA_MAX_PAGE_SIZE))


def paginate_queryset(queryset: QuerySet, page: int, page_size: int) -> dict:
    count = queryset.count()
    total_pages = math.ceil(count / page_size) if count else 1
    page = min(page, total_pages)
    offset = (page - 1) * page_size
    results = list(queryset[offset : offset + page_size])
    return {
        "count": count,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "results": results,
    }
