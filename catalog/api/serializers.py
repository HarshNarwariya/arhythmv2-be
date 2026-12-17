from django.db.models import Count, Sum
from rest_framework import serializers

from catalog.models import Actor, Album, Artist, Language, Playlist, Song


class PopularAlbumSerializer(serializers.ModelSerializer):
    artists = serializers.SerializerMethodField()

    class Meta:
        model = Album
        fields = [
            "id",
            "title",
            "year",
            "thumbnail_300",
            "thumbnail_1200",
            "artists",
        ]

    def get_artists(self, album: Album) -> list[str]:
        names: list[str] = []
        seen: set[str] = set()
        for song in album.songs.all():
            for artist in song.artists.all():
                if artist.name in seen:
                    continue
                seen.add(artist.name)
                names.append(artist.name)
        return names


class PopularArtistSerializer(serializers.ModelSerializer):
    class Meta:
        model = Artist
        fields = [
            "id",
            "name",
            "thumbnail_300",
            "thumbnail_1200",
        ]


class PlaybackSongSerializer(serializers.ModelSerializer):
    """Song payload for lists and the player (includes stream path)."""

    artists = serializers.SerializerMethodField()
    artist_ids = serializers.SerializerMethodField()
    album_id = serializers.IntegerField(source="album.id", read_only=True)
    album_title = serializers.CharField(source="album.title", read_only=True)
    thumbnail_300 = serializers.CharField(source="album.thumbnail_300", read_only=True)
    thumbnail_1200 = serializers.CharField(source="album.thumbnail_1200", read_only=True)

    class Meta:
        model = Song
        fields = [
            "id",
            "original_name",
            "duration",
            "count",
            "url",
            "artists",
            "artist_ids",
            "album_id",
            "album_title",
            "thumbnail_300",
            "thumbnail_1200",
        ]

    def get_artists(self, song: Song) -> list[str]:
        return [artist.name for artist in song.artists.all()]

    def get_artist_ids(self, song: Song) -> list[int]:
        return list(song.artists.order_by("name").values_list("id", flat=True))


# Alias for home recommendations (same shape).
RecommendedSongSerializer = PlaybackSongSerializer


class SearchSongSerializer(serializers.ModelSerializer):
    """Search hit for songs (no stream URL; playback loads song detail separately)."""

    artists = serializers.SerializerMethodField()
    album_title = serializers.CharField(source="album.title", read_only=True)
    thumbnail_300 = serializers.CharField(source="album.thumbnail_300", read_only=True)

    class Meta:
        model = Song
        fields = [
            "id",
            "original_name",
            "artists",
            "album_title",
            "thumbnail_300",
        ]

    def get_artists(self, song: Song) -> list[str]:
        return [artist.name for artist in song.artists.all()]


class SearchActorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Actor
        fields = ["id", "name", "thumbnail_300", "thumbnail_1200"]


class SearchLanguageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Language
        fields = ["id", "name"]


class LibraryPlaylistSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="user.username", read_only=True)
    thumbnail_300 = serializers.SerializerMethodField()

    class Meta:
        model = Playlist
        fields = [
            "id",
            "name",
            "privacy_type",
            "owner_name",
            "thumbnail_300",
            "updated_at",
        ]

    def get_thumbnail_300(self, playlist: Playlist) -> str:
        annotated = getattr(playlist, "cover_thumbnail_300", None)
        if annotated:
            return annotated
        return ""


class PlaylistDetailSerializer(serializers.ModelSerializer):
    owner_name = serializers.CharField(source="user.username", read_only=True)
    thumbnail_300 = serializers.SerializerMethodField()
    song_count = serializers.IntegerField(read_only=True)
    total_duration_seconds = serializers.FloatField(read_only=True)

    class Meta:
        model = Playlist
        fields = [
            "id",
            "name",
            "privacy_type",
            "owner_name",
            "thumbnail_300",
            "song_count",
            "total_duration_seconds",
            "created_at",
            "updated_at",
        ]

    def get_thumbnail_300(self, playlist: Playlist) -> str:
        annotated = getattr(playlist, "cover_thumbnail_300", None)
        if annotated:
            return annotated
        return ""


def annotate_playlist_stats(queryset):
    return queryset.annotate(
        song_count=Count("playlist_songs", distinct=True),
        total_duration_seconds=Sum("playlist_songs__song__duration"),
    )