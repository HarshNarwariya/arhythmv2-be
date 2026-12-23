from django.contrib import admin

from hyakutake import models


class MediaInline(admin.TabularInline):
    model = models.Media
    extra = 0
    fields = [
        "order",
        "title",
        "media_type",
        "file_id",
        "thumbnail_id",
        "duration_seconds",
    ]
    ordering = ["order", "id"]
    show_change_link = True


@admin.register(models.Album)
class AlbumAdmin(admin.ModelAdmin):
    list_display = ["id", "title", "thumbnail_id", "created_at", "updated_at"]
    search_fields = ["title", "description"]
    readonly_fields = ["created_at", "updated_at"]
    inlines = [MediaInline]


@admin.register(models.Media)
class MediaAdmin(admin.ModelAdmin):
    list_display = [
        "id",
        "title",
        "album",
        "media_type",
        "order",
        "duration_seconds",
        "file_id",
    ]
    list_filter = ["media_type", "album"]
    search_fields = ["title", "file_id", "thumbnail_id", "text_content"]
    autocomplete_fields = ["album"]
    ordering = ["album", "order", "id"]
    readonly_fields = ["created_at", "updated_at"]