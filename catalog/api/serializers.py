from rest_framework import serializers

from catalog.models import Album, Artist, Song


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
            "url",
            "artists",
            "album_id",
            "album_title",
            "thumbnail_300",
            "thumbnail_1200",
        ]

    def get_artists(self, song: Song) -> list[str]:
        return [artist.name for artist in song.artists.all()]


# Alias for home recommendations (same shape).
RecommendedSongSerializer = PlaybackSongSerializer