from django.urls import path

from admin_actions.views import DownloadDBJsonView, DownloadDBView

urlpatterns = [
    path("download-db/", DownloadDBView.as_view(), name="download-db"),
    path("db-to-json/", DownloadDBJsonView.as_view(), name="db-to-json"),
]