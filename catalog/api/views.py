from __future__ import annotations

from typing import Optional

from django.db.models import OuterRef, Prefetch, Subquery
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from rest_framework import status

from catalog.api.serializers import (
    LibraryPlaylistSerializer,
    PlaybackSongSerializer,
    PlaylistDetailSerializer,
    PopularAlbumSerializer,
    PopularArtistSerializer,
    RecommendedSongSerializer,
    annotate_playlist_stats,
)
from catalog.models import Album, Artist, Playlist, PlaylistSong, Song


def _parse_limit(request: Request) -> int:
    try:
        limit = int(request.query_params.get("limit", "12"))
    except (TypeError, ValueError):
        limit = 12
    return max(1, min(limit, 50))


LIBRARY_PLAYLIST_MAX_LIMIT = 200


def _parse_library_playlist_limit(request: Request, default: int = 24) -> int:
    try:
        limit = int(request.query_params.get("limit", str(default)))
    except (TypeError, ValueError):
        limit = default
    return max(1, min(limit, LIBRARY_PLAYLIST_MAX_LIMIT))


def _playlists_for_user_queryset(user):
    first_track_thumb = (
        PlaylistSong.objects.filter(playlist_id=OuterRef("pk"))
        .order_by("id")
        .values("song__album__thumbnail_300")[:1]
    )
    return (
        Playlist.objects.filter(user=user)
        .select_related("user")
        .annotate(cover_thumbnail_300=Subquery(first_track_thumb))
        .order_by("-updated_at")
    )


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


class ArtistDetailView(APIView):
    permission_classes = [AllowAny]

    def get(self, request: Request, artist_id: int) -> Response:
        artist = Artist.objects.filter(pk=artist_id).first()
        if artist is None:
            return Response({"detail": "Artist not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PopularArtistSerializer(artist).data)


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


def _playlist_for_user(user, playlist_id: int) -> Optional[Playlist]:
    queryset = annotate_playlist_stats(_playlists_for_user_queryset(user))
    return queryset.filter(pk=playlist_id).first()


class PlaylistDetailView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, playlist_id: int) -> Response:
        playlist = _playlist_for_user(request.user, playlist_id)
        if playlist is None:
            return Response({"detail": "Playlist not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(PlaylistDetailSerializer(playlist).data)


class PlaylistTracksView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request: Request, playlist_id: int) -> Response:
        playlist = Playlist.objects.filter(pk=playlist_id, user=request.user).first()
        if playlist is None:
            return Response({"detail": "Playlist not found."}, status=status.HTTP_404_NOT_FOUND)
        limit = _parse_tracks_limit(request)
        links = (
            PlaylistSong.objects.filter(playlist_id=playlist_id)
            .select_related("song__album")
            .prefetch_related(
                Prefetch("song__artists", queryset=Artist.objects.order_by("name")),
            )
            .order_by("id")[:limit]
        )
        songs = [link.song for link in links]
        return Response({"results": PlaybackSongSerializer(songs, many=True).data})


class MyPlaylistsView(APIView):
    """Playlists owned by the authenticated user (library sidebar / full list)."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        limit = _parse_library_playlist_limit(request)
        queryset = _playlists_for_user_queryset(request.user)
        total = queryset.count()
        playlists = queryset[:limit]
        return Response(
            {
                "results": LibraryPlaylistSerializer(playlists, many=True).data,
                "total": total,
                "limit": limit,
            }
        )