from django.urls import path

from catalog.api import views

urlpatterns = [
    path("search/", views.CatalogSearchView.as_view(), name="catalog-search"),
    path(
        "popular-albums-and-singles/",
        views.PopularAlbumsAndSinglesView.as_view(),
        name="popular-albums-and-singles",
    ),
    path(
        "popular-artists/",
        views.PopularArtistsView.as_view(),
        name="popular-artists",
    ),
    path(
        "artists/<int:artist_id>/",
        views.ArtistDetailView.as_view(),
        name="artist-detail",
    ),
    path(
        "albums/<int:album_id>/",
        views.AlbumDetailView.as_view(),
        name="album-detail",
    ),
    path(
        "actors/<int:actor_id>/",
        views.ActorDetailView.as_view(),
        name="actor-detail",
    ),
    path(
        "actors/<int:actor_id>/albums/",
        views.ActorAlbumsView.as_view(),
        name="actor-albums",
    ),
    path(
        "languages/<int:language_id>/",
        views.LanguageDetailView.as_view(),
        name="language-detail",
    ),
    path(
        "languages/<int:language_id>/tracks/",
        views.LanguageTracksView.as_view(),
        name="language-tracks",
    ),
    path(
        "recommended-for-today/",
        views.RecommendedForTodayView.as_view(),
        name="recommended-for-today",
    ),
    path("songs/<int:song_id>/", views.SongDetailView.as_view(), name="song-detail"),
    path(
        "albums/<int:album_id>/tracks/",
        views.AlbumTracksView.as_view(),
        name="album-tracks",
    ),
    path(
        "artists/<int:artist_id>/tracks/",
        views.ArtistTracksView.as_view(),
        name="artist-tracks",
    ),
    path(
        "me/playlists/",
        views.MyPlaylistsView.as_view(),
        name="my-playlists",
    ),
    path(
        "playlists/<int:playlist_id>/",
        views.PlaylistDetailView.as_view(),
        name="playlist-detail",
    ),
    path(
        "playlists/<int:playlist_id>/tracks/",
        views.PlaylistTracksView.as_view(),
        name="playlist-tracks",
    ),
]