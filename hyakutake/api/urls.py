from django.urls import path

from hyakutake.api import views

urlpatterns = [
    path(
        "albums/recent/",
        views.RecentHyakutakeAlbumsView.as_view(),
        name="hyakutake-recent-albums",
    ),
    path(
        "media/recommended-for-today/",
        views.RecommendedForTodayHyakutakeMediaView.as_view(),
        name="hyakutake-recommended-for-today",
    ),
]