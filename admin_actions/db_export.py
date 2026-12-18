from catalog.models import Actor, Album, Artist, Language, Song


def get_database_as_dict() -> dict:
    """
    Export catalog data for backup / restore (same shape as arhythm-be-dev-v2).
    """
    data = {
        "actors": [],
        "artists": [],
        "languages": [],
        "albums": [],
        "songs": [],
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

    return data