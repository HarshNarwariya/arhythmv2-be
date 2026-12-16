from django.db.models import Prefetch
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework import status

from catalog.api.serializers import (
    PlaybackSongSerializer,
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


def _parse_tracks_limit(request: Request) -> int:
    try:
        limit = int(request.query_params.get("limit", "200"))
    except (TypeError, ValueError):
        limit = 200
    return max(1, min(limit, 500))


def _playback_songs_queryset():
    return Song.objects.select_related("album").prefetch_related(
        Prefetch("artists", queryset=Artist.objects.order_by("name")),
    )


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

    permission_classes = [IsAuthenticated]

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


class SongDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, song_id: int) -> Response:
        song = _playback_songs_queryset().filter(pk=song_id).first()
        if song is None:
            return Response({"detail": "Song not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PlaybackSongSerializer(song).data)


class AlbumTracksView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, album_id: int) -> Response:
        if not Album.objects.filter(pk=album_id).exists():
            return Response({"detail": "Album not found."}, status=status.HTTP_404_NOT_FOUND)
        limit = _parse_tracks_limit(request)
        songs = (
            _playback_songs_queryset()
            .filter(album_id=album_id)
            .order_by("title")[:limit]
        )
        return Response({"results": PlaybackSongSerializer(songs, many=True).data})


class ArtistTracksView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, artist_id: int) -> Response:
        if not Artist.objects.filter(pk=artist_id).exists():
            return Response({"detail": "Artist not found."}, status=status.HTTP_404_NOT_FOUND)
        limit = _parse_tracks_limit(request)
        songs = (
            _playback_songs_queryset()
            .filter(artists__id=artist_id)
            .distinct()
            .order_by("-count", "title")[:limit]
        )
        return Response({"results": PlaybackSongSerializer(songs, many=True).data})