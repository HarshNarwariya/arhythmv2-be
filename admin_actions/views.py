import secrets

from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_actions.db_export import get_database_as_dict


def _is_authorized(request) -> bool:
    expected = settings.ADMIN_ACTIONS_SECRET_KEY
    if not expected:
        return False
    provided = request.query_params.get("admin_actions_secret_key") or ""
    return secrets.compare_digest(provided, expected)


class DownloadDBView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, *args, **kwargs):
        if not _is_authorized(request):
            return Response({"detail": "Unauthorized"}, status=403)

        as_filename = request.query_params.get("as_filename", "db.sqlite3")
        db_path = settings.DATABASES["default"]["NAME"]
        try:
            return FileResponse(
                open(db_path, "rb"),
                as_attachment=True,
                filename=as_filename,
            )
        except FileNotFoundError:
            raise Http404("File not found") from None


class DownloadDBJsonView(APIView):
    """Return catalog rows as JSON (v2-compatible export shape)."""

    authentication_classes = []
    permission_classes = []

    def get(self, request, *args, **kwargs):
        if not _is_authorized(request):
            return Response({"detail": "Unauthorized"}, status=403)

        return Response(get_database_as_dict())