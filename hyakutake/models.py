from django.db import models


class Album(models.Model):
    title = models.CharField(max_length=255)
    thumbnail_id = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()

    class Meta:
        db_table = "hyakutake_album"
        ordering = ["title"]
        verbose_name = "album"
        verbose_name_plural = "albums"

    def __str__(self) -> str:
        return self.title


class Media(models.Model):
    class MediaType(models.TextChoices):
        VIDEO = "video", "Video"
        AUDIO = "audio", "Audio"
        TEXT = "text", "Text"
        IMAGE = "image", "Image"
        PDF = "pdf", "PDF"

    title = models.CharField(max_length=255)
    media_type = models.CharField(max_length=10, choices=MediaType.choices)
    file_id = models.CharField(max_length=255, blank=True)
    thumbnail_id = models.CharField(max_length=255, blank=True)
    text_content = models.TextField(blank=True)
    order = models.PositiveIntegerField(db_column="order", default=0)
    duration_seconds = models.PositiveIntegerField(null=True, blank=True)
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()
    album = models.ForeignKey(
        Album,
        on_delete=models.CASCADE,
        related_name="media_items",
        db_column="album_id",
    )

    class Meta:
        db_table = "hyakutake_media"
        ordering = ["album_id", "order"]
        verbose_name = "media"
        verbose_name_plural = "media"

    def __str__(self) -> str:
        return self.title