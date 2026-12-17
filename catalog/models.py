from django.conf import settings
from django.db import models


class Language(models.Model):
    name = models.CharField(max_length=255, unique=True)

    class Meta:
        db_table = "language_language"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Artist(models.Model):
    name = models.CharField(max_length=255, unique=True)
    thumbnail_300 = models.CharField(max_length=10000, db_column="thumbnail300x300")
    thumbnail_1200 = models.CharField(max_length=10000, db_column="thumbnail1200x1200")

    class Meta:
        db_table = "artist_artist"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Actor(models.Model):
    name = models.CharField(max_length=255, unique=True)
    thumbnail_300 = models.CharField(max_length=10000, db_column="thumbnail300x300")
    thumbnail_1200 = models.CharField(max_length=10000, db_column="thumbnail1200x1200")

    class Meta:
        db_table = "actor_actor"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Album(models.Model):
    code = models.CharField(max_length=255, unique=True)
    title = models.CharField(max_length=255, unique=True)
    year = models.IntegerField()
    thumbnail_300 = models.CharField(max_length=10000, db_column="thumbnail300x300")
    thumbnail_1200 = models.CharField(max_length=10000, db_column="thumbnail1200x1200")
    actors = models.ManyToManyField(Actor, through="AlbumActor", related_name="albums")

    class Meta:
        db_table = "album_album"
        ordering = ["title"]

    def __str__(self) -> str:
        return self.title


class Song(models.Model):
    title = models.CharField(max_length=255, unique=True)
    url = models.CharField(max_length=10000)
    original_name = models.CharField(max_length=255)
    lyrics = models.CharField(max_length=10000)
    count = models.PositiveBigIntegerField()
    liked_count = models.PositiveBigIntegerField()
    duration = models.FloatField(null=True, blank=True)
    short_video_url = models.CharField(max_length=500, null=True, blank=True)
    album = models.ForeignKey(
        Album,
        on_delete=models.CASCADE,
        related_name="songs",
        db_column="album_id",
    )
    artists = models.ManyToManyField(Artist, through="SongArtist", related_name="songs")
    languages = models.ManyToManyField(
        Language,
        through="SongLanguage",
        related_name="songs",
    )

    class Meta:
        db_table = "song_song"
        ordering = ["title"]

    def __str__(self) -> str:
        return self.title


class SongArtist(models.Model):
    song = models.ForeignKey(
        Song,
        on_delete=models.CASCADE,
        db_column="song_id",
    )
    artist = models.ForeignKey(
        Artist,
        on_delete=models.CASCADE,
        db_column="artist_id",
    )

    class Meta:
        db_table = "song_song_artists"
        constraints = [
            models.UniqueConstraint(
                fields=["song", "artist"],
                name="song_song_artists_song_id_artist_id_uniq",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.song_id} → {self.artist_id}"


class SongLanguage(models.Model):
    song = models.ForeignKey(
        Song,
        on_delete=models.CASCADE,
        db_column="song_id",
    )
    language = models.ForeignKey(
        Language,
        on_delete=models.CASCADE,
        db_column="language_id",
    )

    class Meta:
        db_table = "song_song_languages"
        constraints = [
            models.UniqueConstraint(
                fields=["song", "language"],
                name="song_song_languages_song_id_language_id_uniq",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.song_id} → {self.language_id}"


class AlbumActor(models.Model):
    album = models.ForeignKey(
        Album,
        on_delete=models.CASCADE,
        db_column="album_id",
    )
    actor = models.ForeignKey(
        Actor,
        on_delete=models.CASCADE,
        db_column="actor_id",
    )

    class Meta:
        db_table = "album_album_actors"
        constraints = [
            models.UniqueConstraint(
                fields=["album", "actor"],
                name="album_album_actors_album_id_actor_id_uniq",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.album_id} → {self.actor_id}"


class LikedSong(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="song_likes",
        db_column="user_id",
    )
    song = models.ForeignKey(
        Song,
        on_delete=models.CASCADE,
        related_name="user_likes",
        db_column="song_id",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "catalog_likedsong"
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "song"],
                name="catalog_likedsong_user_song_uniq",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.user_id} ♥ {self.song_id}"


class Playlist(models.Model):
    class PrivacyType(models.TextChoices):
        PUBLIC = "Public", "Public"
        PRIVATE = "Private", "Private"

    name = models.CharField(max_length=255, unique=True)
    privacy_type = models.CharField(
        max_length=7,
        choices=PrivacyType.choices,
        default=PrivacyType.PUBLIC,
    )
    created_at = models.DateTimeField()
    updated_at = models.DateTimeField()
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="playlists",
        db_column="user_id",
    )

    class Meta:
        db_table = "songs_playlist"
        ordering = ["-updated_at"]

    def __str__(self) -> str:
        return self.name


class PlaylistSong(models.Model):
    playlist = models.ForeignKey(
        Playlist,
        on_delete=models.CASCADE,
        related_name="playlist_songs",
        db_column="playlist_id",
    )
    song = models.ForeignKey(
        Song,
        on_delete=models.CASCADE,
        related_name="playlist_entries",
        db_column="song_id",
    )

    class Meta:
        db_table = "songs_playlistsong"
        constraints = [
            models.UniqueConstraint(
                fields=["playlist", "song"],
                name="songs_playlistsong_playlist_id_song_id_uniq",
            ),
        ]

    def __str__(self) -> str:
        return f"playlist {self.playlist_id} → song {self.song_id}"