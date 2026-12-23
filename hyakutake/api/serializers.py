from django.db import models
from rest_framework import serializers

from hyakutake.models import Album, Media


class HyakutakeAlbumSerializer(serializers.ModelSerializer):
    media_count = serializers.IntegerField(read_only=True, required=False)

    class Meta:
        model = Album
        fields = [
            "id",
            "title",
            "thumbnail_id",
            "description",
            "created_at",
            "updated_at",
            "media_count",
        ]


class HyakutakeAlbumDetailSerializer(HyakutakeAlbumSerializer):
    media_type_counts = serializers.SerializerMethodField()

    class Meta(HyakutakeAlbumSerializer.Meta):
        fields = [*HyakutakeAlbumSerializer.Meta.fields, "media_type_counts"]

    def get_media_type_counts(self, album: Album) -> dict[str, int]:
        counts = {choice.value: 0 for choice in Media.MediaType}
        rows = (
            Media.objects.filter(album=album)
            .values("media_type")
            .annotate(count=models.Count("id"))
        )
        for row in rows:
            counts[row["media_type"]] = row["count"]
        return counts


class HyakutakeMediaPlaylistEntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = Media
        fields = ["id", "title", "media_type", "order", "duration_seconds"]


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
            "text_content",
            "duration_seconds",
            "order",
            "created_at",
            "updated_at",
        ]