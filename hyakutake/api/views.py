from __future__ import annotations

from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from hyakutake.api.serializers import HyakutakeAlbumSerializer, HyakutakeMediaSerializer
from hyakutake.models import Album, Media

HYAKUTAKE_SHELF_DEFAULT_LIMIT = 12
HYAKUTAKE_SHELF_MAX_LIMIT = 24


def _parse_shelf_limit(request: Request) -> int:
    try:
        limit = int(request.query_params.get("limit", str(HYAKUTAKE_SHELF_DEFAULT_LIMIT)))
    except (TypeError, ValueError):
        limit = HYAKUTAKE_SHELF_DEFAULT_LIMIT
    return max(1, min(limit, HYAKUTAKE_SHELF_MAX_LIMIT))


class RecentHyakutakeAlbumsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        limit = _parse_shelf_limit(request)
        albums = Album.objects.order_by("-created_at", "-id")[:limit]
        data = HyakutakeAlbumSerializer(albums, many=True).data
        return Response({"results": data})


class RecommendedForTodayHyakutakeMediaView(APIView):
    """Random Hyakutake media sample for the home shelf."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        limit = _parse_shelf_limit(request)
        media_items = Media.objects.select_related("album").order_by("?")[:limit]
        data = HyakutakeMediaSerializer(media_items, many=True).data
        return Response({"results": data})