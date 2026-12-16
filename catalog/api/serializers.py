from rest_framework import serializers

from catalog.models import Album, Artist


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