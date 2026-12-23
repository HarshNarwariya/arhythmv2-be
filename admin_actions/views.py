from __future__ import annotations

import json
import secrets
import tempfile
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from rest_framework.response import Response
from rest_framework.views import APIView

from admin_actions.db_export import get_database_as_dict
from admin_actions.email_backup import resolve_backup_recipient, send_backup_email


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
    """Return catalog and Hyakutake rows as JSON (v2-compatible catalog + hyakutake keys)."""

    authentication_classes = []
    permission_classes = []

    def get(self, request, *args, **kwargs):
        if not _is_authorized(request):
            return Response({"detail": "Unauthorized"}, status=403)

        return Response(get_database_as_dict())


class EmailDBView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, *args, **kwargs):
        if not _is_authorized(request):
            return Response({"detail": "Unauthorized"}, status=403)

        to_email = resolve_backup_recipient(request)
        if not to_email:
            return Response(
                {"detail": "Set ADMIN_ACTIONS_EMAIL_TO or pass to_email query param."},
                status=400,
            )

        as_filename = request.query_params.get("as_filename", "db.sqlite3")
        db_path = Path(settings.DATABASES["default"]["NAME"])
        if not db_path.is_file():
            raise Http404("File not found")

        try:
            send_backup_email(
                to_email=to_email,
                subject="ARhythm — database backup (SQLite)",
                body=f"Attached: {as_filename}",
                attachment_path=str(db_path),
                attachment_filename=as_filename,
                mimetype="application/x-sqlite3",
            )
        except Exception as exc:
            return Response(
                {"detail": f"Failed to send email: {exc}"},
                status=502,
            )

        return Response({"message": f"Database file emailed to {to_email}."})


class EmailDBJsonView(APIView):
    """Email catalog + Hyakutake export JSON; temp file is removed after send."""

    authentication_classes = []
    permission_classes = []

    def get(self, request, *args, **kwargs):
        if not _is_authorized(request):
            return Response({"detail": "Unauthorized"}, status=403)

        to_email = resolve_backup_recipient(request)
        if not to_email:
            return Response(
                {"detail": "Set ADMIN_ACTIONS_EMAIL_TO or pass to_email query param."},
                status=400,
            )

        as_filename = request.query_params.get("as_filename", "arhythm-backup.json")
        temp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                suffix=".json",
                delete=False,
                encoding="utf-8",
            ) as handle:
                json.dump(get_database_as_dict(), handle, ensure_ascii=False)
                temp_path = Path(handle.name)

            send_backup_email(
                to_email=to_email,
                subject="ARhythm — catalog + Hyakutake backup (JSON)",
                body=f"Attached: {as_filename}",
                attachment_path=str(temp_path),
                attachment_filename=as_filename,
                mimetype="application/json",
            )
        except Exception as exc:
            return Response(
                {"detail": f"Failed to send email: {exc}"},
                status=502,
            )
        finally:
            if temp_path is not None and temp_path.is_file():
                temp_path.unlink()

        return Response({"message": f"Catalog JSON emailed to {to_email}."})