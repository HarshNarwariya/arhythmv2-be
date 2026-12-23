from rest_framework import serializers

from hyakutake.models import Album, Media


class HyakutakeAlbumSerializer(serializers.ModelSerializer):
    class Meta:
        model = Album
        fields = [
            "id",
            "title",
            "thumbnail_id",
            "description",
            "created_at",
            "updated_at",
        ]


class HyakutakeMediaSerializer(serializers.ModelSerializer):
    album_id = serializers.IntegerField(source="album.id", read_only=True)
    album_title = serializers.CharField(source="album.title", read_only=True)

    class Meta:
        model = Media
        fields = [
            "id",
            "title",
            "media_type",
            "file_id",
            "thumbnail_id",
            "album_id",
            "album_title",
            "duration_seconds",
            "created_at",
            "updated_at",
        ]