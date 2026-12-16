from django.contrib import admin

from catalog import models


class SongArtistInline(admin.TabularInline):
    model = models.SongArtist
    extra = 0
    autocomplete_fields = ["artist"]


class SongLanguageInline(admin.TabularInline):
    model = models.SongLanguage
    extra = 0
    autocomplete_fields = ["language"]


class AlbumActorInline(admin.TabularInline):
    model = models.AlbumActor
    extra = 0
    autocomplete_fields = ["actor"]


class AlbumSongInline(admin.TabularInline):
    model = models.Song
    extra = 0
    fields = ("title", "original_name", "duration", "count", "liked_count")
    show_change_link = True


@admin.register(models.Language)
class LanguageAdmin(admin.ModelAdmin):
    search_fields = ["name"]
    list_display = ["id", "name"]


@admin.register(models.Artist)
class ArtistAdmin(admin.ModelAdmin):
    search_fields = ["name"]
    list_display = ["id", "name"]
    list_per_page = 50


@admin.register(models.Actor)
class ActorAdmin(admin.ModelAdmin):
    search_fields = ["name"]
    list_display = ["id", "name"]


@admin.register(models.Album)
class AlbumAdmin(admin.ModelAdmin):
    search_fields = ["title", "code"]
    list_display = ["id", "code", "title", "year"]
    inlines = [AlbumActorInline, AlbumSongInline]


@admin.register(models.Song)
class SongAdmin(admin.ModelAdmin):
    search_fields = ["title", "original_name", "album__title"]
    list_display = ["id", "title", "album", "duration", "count", "liked_count"]
    autocomplete_fields = ["album"]
    inlines = [SongArtistInline, SongLanguageInline]