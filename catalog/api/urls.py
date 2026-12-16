from django.urls import path

from catalog.api import views

urlpatterns = [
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
]