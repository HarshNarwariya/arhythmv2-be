from django.urls import path

from admin_actions.views import (
    DownloadDBJsonView,
    DownloadDBView,
    EmailDBJsonView,
    EmailDBView,
)

urlpatterns = [
    path("download-db/", DownloadDBView.as_view(), name="download-db"),
    path("db-to-json/", DownloadDBJsonView.as_view(), name="db-to-json"),
    path("email-db/", EmailDBView.as_view(), name="email-db"),
    path("email-db-json/", EmailDBJsonView.as_view(), name="email-db-json"),
]