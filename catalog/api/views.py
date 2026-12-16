from django.db.models import Prefetch
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from catalog.api.serializers import (
    PopularAlbumSerializer,
    PopularArtistSerializer,
    RecommendedSongSerializer,
)
from catalog.models import Album, Artist, Song


def _parse_limit(request: Request) -> int:
    try:
        limit = int(request.query_params.get("limit", "12"))
    except (TypeError, ValueError):
        limit = 12
    return max(1, min(limit, 50))


class PopularAlbumsAndSinglesView(APIView):
    """Random album sample (placeholder until real popularity ranking)."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        limit = _parse_limit(request)

        songs_qs = Song.objects.prefetch_related(
            Prefetch("artists", queryset=Artist.objects.order_by("name")),
        )
        albums = Album.objects.prefetch_related(
            Prefetch("songs", queryset=songs_qs),
        ).order_by("?")[:limit]

        data = PopularAlbumSerializer(albums, many=True).data
        return Response({"results": data})


class PopularArtistsView(APIView):
    """Random artist sample (placeholder until real popularity ranking)."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        limit = _parse_limit(request)

        artists = Artist.objects.order_by("?")[:limit]
        data = PopularArtistSerializer(artists, many=True).data
        return Response({"results": data})


class RecommendedForTodayView(APIView):
    """Random song sample for home recommendations (placeholder)."""

    permission_classes = [AllowAny]

    def get(self, request: Request) -> Response:
        limit = _parse_limit(request)

        songs = (
            Song.objects.select_related("album")
            .prefetch_related(
                Prefetch("artists", queryset=Artist.objects.order_by("name")),
            )
            .order_by("?")[:limit]
        )

        data = RecommendedSongSerializer(songs, many=True).data
        return Response({"results": data})