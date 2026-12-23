from django.urls import path

from hyakutake.api import views

urlpatterns = [
    path("search/", views.HyakutakeSearchView.as_view(), name="hyakutake-search"),
    path(
        "albums/recent/",
        views.RecentHyakutakeAlbumsView.as_view(),
        name="hyakutake-recent-albums",
    ),
    path("albums/", views.HyakutakeAlbumListView.as_view(), name="hyakutake-album-list"),
    path(
        "media/recommended-for-today/",
        views.RecommendedForTodayHyakutakeMediaView.as_view(),
        name="hyakutake-recommended-for-today",
    ),
    path(
        "albums/<int:album_id>/",
        views.HyakutakeAlbumDetailView.as_view(),
        name="hyakutake-album-detail",
    ),
    path(
        "albums/<int:album_id>/media/",
        views.HyakutakeAlbumMediaListView.as_view(),
        name="hyakutake-album-media",
    ),
    path(
        "albums/<int:album_id>/media/playlist/",
        views.HyakutakeAlbumMediaPlaylistView.as_view(),
        name="hyakutake-album-media-playlist",
    ),
    path(
        "media/<int:media_id>/",
        views.HyakutakeMediaDetailView.as_view(),
        name="hyakutake-media-detail",
    ),
]