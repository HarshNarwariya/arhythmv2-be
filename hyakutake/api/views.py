from __future__ import annotations

from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from hyakutake.api.pagination import (
    paginate_queryset,
    parse_hyakutake_page,
    parse_hyakutake_page_size,
)
from django.db.models import Count, Q

from hyakutake.api.serializers import (
    HyakutakeAlbumDetailSerializer,
    HyakutakeAlbumSerializer,
    HyakutakeMediaPlaylistEntrySerializer,
    HyakutakeMediaSerializer,
)
from hyakutake.models import Album, Media

HYAKUTAKE_SHELF_DEFAULT_LIMIT = 12
HYAKUTAKE_SHELF_MAX_LIMIT = 24
HYAKUTAKE_SEARCH_MAX_LIMIT = 50
HYAKUTAKE_SEARCH_DEFAULT_LIMIT = 8


def _parse_search_limit(request: Request, default: int = HYAKUTAKE_SEARCH_DEFAULT_LIMIT) -> int:
    try:
        limit = int(request.query_params.get("limit", str(default)))
    except (TypeError, ValueError):
        limit = default
    return max(1, min(limit, HYAKUTAKE_SEARCH_MAX_LIMIT))


def _parse_shelf_limit(request: Request) -> int:
    try:
        limit = int(request.query_params.get("limit", str(HYAKUTAKE_SHELF_DEFAULT_LIMIT)))
    except (TypeError, ValueError):
        limit = HYAKUTAKE_SHELF_DEFAULT_LIMIT
    return max(1, min(limit, HYAKUTAKE_SHELF_MAX_LIMIT))


class HyakutakeSearchView(APIView):
    """Search Hyakutake albums and media."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        limit = _parse_search_limit(request)
        query = (request.query_params.get("q") or "").strip()
        if len(query) < 1:
            return Response({"query": "", "albums": [], "media": []})

        albums = (
            Album.objects.filter(Q(title__icontains=query) | Q(description__icontains=query))
            .annotate(media_count=Count("media_items"))
            .order_by("title")[:limit]
        )
        media_items = (
            Media.objects.select_related("album")
            .filter(
                Q(title__icontains=query)
                | Q(text_content__icontains=query)
                | Q(album__title__icontains=query),
            )
            .distinct()
            .order_by("album__title", "order", "id")[:limit]
        )
        return Response(
            {
                "query": query,
                "albums": HyakutakeAlbumSerializer(albums, many=True).data,
                "media": HyakutakeMediaSerializer(media_items, many=True).data,
            }
        )


class HyakutakeAlbumListView(APIView):
    """Paginated list of all Hyakutake albums."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        page = parse_hyakutake_page(request)
        page_size = parse_hyakutake_page_size(request)
        queryset = (
            Album.objects.annotate(media_count=Count("media_items"))
            .order_by("-created_at", "-id")
        )
        payload = paginate_queryset(queryset, page, page_size)
        payload["results"] = HyakutakeAlbumSerializer(payload["results"], many=True).data
        return Response(payload)


class RecentHyakutakeAlbumsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        limit = _parse_shelf_limit(request)
        albums = (
            Album.objects.annotate(media_count=Count("media_items"))
            .order_by("-created_at", "-id")[:limit]
        )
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


class HyakutakeAlbumDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request, album_id: int) -> Response:
        album = (
            Album.objects.filter(pk=album_id)
            .annotate(media_count=Count("media_items"))
            .first()
        )
        if album is None:
            return Response({"detail": "Album not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(HyakutakeAlbumDetailSerializer(album).data)


class HyakutakeAlbumMediaListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request, album_id: int) -> Response:
        album = Album.objects.filter(pk=album_id).first()
        if album is None:
            return Response({"detail": "Album not found."}, status=status.HTTP_404_NOT_FOUND)

        page = parse_hyakutake_page(request)
        page_size = parse_hyakutake_page_size(request)
        queryset = Media.objects.filter(album=album).order_by("order", "id")
        media_type = request.query_params.get("media_type")
        if media_type in {choice.value for choice in Media.MediaType}:
            queryset = queryset.filter(media_type=media_type)
        payload = paginate_queryset(queryset, page, page_size)
        payload["results"] = HyakutakeMediaSerializer(payload["results"], many=True).data
        return Response(payload)


class HyakutakeMediaDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request, media_id: int) -> Response:
        media = Media.objects.select_related("album").filter(pk=media_id).first()
        if media is None:
            return Response({"detail": "Media not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(HyakutakeMediaSerializer(media).data)


class HyakutakeAlbumMediaPlaylistView(APIView):
    """Ordered album media for play navigation (lightweight playlist)."""

    permission_classes = [AllowAny]

    def get(self, request: Request, album_id: int) -> Response:
        album = Album.objects.filter(pk=album_id).first()
        if album is None:
            return Response({"detail": "Album not found."}, status=status.HTTP_404_NOT_FOUND)
        items = Media.objects.filter(album=album).order_by("order", "id")
        data = HyakutakeMediaPlaylistEntrySerializer(items, many=True).data
        return Response({"results": data})