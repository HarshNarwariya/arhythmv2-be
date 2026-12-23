from catalog.models import Actor, Album, Artist, Language, Song
from hyakutake.models import Album as HyakutakeAlbum
from hyakutake.models import Media as HyakutakeMedia


def get_database_as_dict() -> dict:
    """
    Export catalog and Hyakutake data for backup / restore.

    Catalog keys match arhythm-be-dev-v2; Hyakutake uses ``hyakutake_albums`` and
    ``hyakutake_media``.
    """
    data = {
        "actors": [],
        "artists": [],
        "languages": [],
        "albums": [],
        "songs": [],
        "hyakutake_albums": [],
        "hyakutake_media": [],
    }

    for actor in Actor.objects.all():
        data["actors"].append(
            {
                "id": actor.id,
                "name": actor.name,
                "thumbnail300x300": actor.thumbnail_300,
                "thumbnail1200x1200": actor.thumbnail_1200,
            }
        )

    for artist in Artist.objects.all():
        data["artists"].append(
            {
                "id": artist.id,
                "name": artist.name,
                "thumbnail300x300": artist.thumbnail_300,
                "thumbnail1200x1200": artist.thumbnail_1200,
            }
        )

    for language in Language.objects.all():
        data["languages"].append(
            {
                "id": language.id,
                "name": language.name,
            }
        )

    for album in Album.objects.prefetch_related("actors"):
        data["albums"].append(
            {
                "id": album.id,
                "code": album.code,
                "title": album.title,
                "year": album.year,
                "thumbnail300x300": album.thumbnail_300,
                "thumbnail1200x1200": album.thumbnail_1200,
                "actors": list(album.actors.values_list("id", flat=True)),
            }
        )

    for song in Song.objects.prefetch_related("artists", "languages"):
        data["songs"].append(
            {
                "id": song.id,
                "title": song.title,
                "url": song.url,
                "original_name": song.original_name,
                "lyrics": song.lyrics,
                "count": song.count,
                "liked_count": song.liked_count,
                "duration": song.duration,
                "short_video_url": song.short_video_url,
                "album_id": song.album_id,
                "artists": list(song.artists.values_list("id", flat=True)),
                "languages": list(song.languages.values_list("id", flat=True)),
            }
        )

    for album in HyakutakeAlbum.objects.all():
        data["hyakutake_albums"].append(
            {
                "id": album.id,
                "title": album.title,
                "thumbnail_id": album.thumbnail_id,
                "description": album.description,
                "created_at": album.created_at.isoformat(),
                "updated_at": album.updated_at.isoformat(),
            }
        )

    for media in HyakutakeMedia.objects.all():
        data["hyakutake_media"].append(
            {
                "id": media.id,
                "title": media.title,
                "media_type": media.media_type,
                "file_id": media.file_id,
                "thumbnail_id": media.thumbnail_id,
                "text_content": media.text_content,
                "order": media.order,
                "duration_seconds": media.duration_seconds,
                "created_at": media.created_at.isoformat(),
                "updated_at": media.updated_at.isoformat(),
                "album_id": media.album_id,
            }
        )

    return data