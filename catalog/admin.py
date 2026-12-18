from django.contrib import admin, messages
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from catalog import admin_forms, models
from catalog.media_urls import catalog_media_url
from catalog.storage import delete_stored_path


def _delete_songs_media(songs, *, request=None) -> list[str]:
    failures: list[str] = []
    for song in songs:
        if not song.url:
            continue
        ok = delete_stored_path(song.url, f"Delete {song.title}")
        if not ok:
            failures.append(song.title)
    if request and failures:
        messages.warning(
            request,
            "Some song files could not be deleted from GitHub: "
            + ", ".join(failures[:5])
            + ("…" if len(failures) > 5 else ""),
        )
    return failures


class ThumbnailAdminMixin:
    thumbnail_preview_field = "custom_thumbnail_preview"

    def custom_thumbnail_preview(self, obj):
        url = catalog_media_url(obj.thumbnail_300)
        if not url:
            return "—"
        return format_html(
            '<img src="{}" alt="" width="300" height="300" '
            'style="border:1px solid #ccc;border-radius:4px;" />',
            url,
        )

    custom_thumbnail_preview.short_description = "Preview"

    def _delete_thumbnails(self, obj, label: str, request=None) -> list[str]:
        failures: list[str] = []
        for field_name in ("thumbnail_300", "thumbnail_1200"):
            stored = getattr(obj, field_name, "")
            if not stored:
                continue
            if not delete_stored_path(stored, f"Delete {field_name} for {label}"):
                failures.append(field_name)
        if request and failures:
            messages.warning(
                request,
                f"Could not delete some GitHub images for “{label}”: {', '.join(failures)}",
            )
        return failures

    def delete_model(self, request, obj):
        self._delete_thumbnails(obj, str(obj), request=request)
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for obj in queryset:
            self._delete_thumbnails(obj, str(obj), request=request)
        super().delete_queryset(request, queryset)


@admin.register(models.Language)
class LanguageAdmin(admin.ModelAdmin):
    search_fields = ["name"]
    list_display = ["id", "name"]


@admin.register(models.Artist)
class ArtistAdmin(ThumbnailAdminMixin, admin.ModelAdmin):
    form = admin_forms.ArtistAdminForm
    search_fields = ["name"]
    list_display = ["id", "name"]
    list_per_page = 50

    def get_fields(self, request, obj=None):
        if obj:
            return [
                "name",
                "thumbnail_300",
                "thumbnail_1200",
                self.thumbnail_preview_field,
            ]
        return ["name", "image_file"]

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return [
                "name",
                "thumbnail_300",
                "thumbnail_1200",
                self.thumbnail_preview_field,
            ]
        return ["thumbnail_300", "thumbnail_1200"]


@admin.register(models.Actor)
class ActorAdmin(ThumbnailAdminMixin, admin.ModelAdmin):
    form = admin_forms.ActorAdminForm
    search_fields = ["name"]
    list_display = ["id", "name"]

    def get_fields(self, request, obj=None):
        if obj:
            return [
                "name",
                "thumbnail_300",
                "thumbnail_1200",
                self.thumbnail_preview_field,
            ]
        return ["name", "image_file"]

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return [
                "name",
                "thumbnail_300",
                "thumbnail_1200",
                self.thumbnail_preview_field,
            ]
        return ["thumbnail_300", "thumbnail_1200"]


class AlbumSongInline(admin.TabularInline):
    model = models.Song
    extra = 0
    fields = ("title", "original_name", "duration", "count", "liked_count")
    show_change_link = True
    readonly_fields = fields


@admin.register(models.Album)
class AlbumAdmin(ThumbnailAdminMixin, admin.ModelAdmin):
    form = admin_forms.AlbumAdminForm
    search_fields = ["title", "code", "actors__name"]
    list_display = ["id", "code", "title", "year"]
    inlines = [AlbumSongInline]

    def delete_model(self, request, obj):
        _delete_songs_media(obj.songs.all(), request=request)
        self._delete_thumbnails(obj, str(obj), request=request)
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        for album in queryset:
            _delete_songs_media(album.songs.all(), request=request)
        for album in queryset:
            self._delete_thumbnails(album, str(album), request=request)
        super().delete_queryset(request, queryset)

    def get_fields(self, request, obj=None):
        if obj:
            return [
                "code",
                "title",
                "year",
                "thumbnail_300",
                "thumbnail_1200",
                "actors",
                self.thumbnail_preview_field,
            ]
        return ["code", "title", "year", "image_file", "actors"]

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return [
                "code",
                "title",
                "year",
                "thumbnail_300",
                "thumbnail_1200",
                self.thumbnail_preview_field,
            ]
        return ["thumbnail_300", "thumbnail_1200"]


@admin.register(models.Song)
class SongAdmin(admin.ModelAdmin):
    form = admin_forms.SongAdminForm
    search_fields = [
        "title",
        "original_name",
        "album__title",
        "artists__name",
        "album__actors__name",
        "languages__name",
    ]
    list_display = [
        "id",
        "original_name",
        "album",
        "count",
        "liked_count",
        "duration_formatted",
    ]
    autocomplete_fields = ["album"]

    def get_fields(self, request, obj=None):
        if obj:
            return [
                "original_name",
                "album",
                "audio_preview",
                "artists",
                "languages",
                "title",
                "url",
                "lyrics",
                "duration",
                "short_video_url",
                "count",
                "liked_count",
            ]
        return [
            "original_name",
            "album",
            "mp3_file",
            "duration",
            "short_video_url",
            "artists",
            "languages",
        ]

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return [
                "original_name",
                "album",
                "audio_preview",
                "title",
                "url",
                "lyrics",
                "duration",
                "short_video_url",
                "count",
                "liked_count",
            ]
        return []

    @admin.display(description="Duration")
    def duration_formatted(self, obj):
        if obj.duration:
            minutes = int(obj.duration // 60)
            seconds = int(obj.duration % 60)
            return f"{minutes}:{seconds:02d}"
        return "—"

    @admin.display(description="Audio")
    def audio_preview(self, obj):
        src = catalog_media_url(obj.url)
        if not src:
            return "—"
        return mark_safe(
            f'<audio controls preload="metadata">'
            f'<source src="{src}" type="audio/mpeg" />'
            f"</audio>"
        )

    def delete_model(self, request, obj):
        _delete_songs_media([obj], request=request)
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        _delete_songs_media(queryset, request=request)
        super().delete_queryset(request, queryset)

    class Media:
        js = ("catalog/admin/js/mp3_duration.js",)