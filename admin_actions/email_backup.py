from __future__ import annotations

from django.conf import settings
from django.core.mail import EmailMessage


def resolve_backup_recipient(request) -> str | None:
    raw = (
        request.query_params.get("to_email")
        or getattr(settings, "ADMIN_ACTIONS_EMAIL_TO", "")
        or ""
    )
    return raw.strip() or None


def send_backup_email(
    *,
    to_email: str,
    subject: str,
    body: str,
    attachment_path: str,
    attachment_filename: str,
    mimetype: str = "application/octet-stream",
) -> None:
    with open(attachment_path, "rb") as handle:
        payload = handle.read()

    message = EmailMessage(
        subject=subject,
        body=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[to_email],
    )
    message.attach(attachment_filename, payload, mimetype)
    message.send(fail_silently=False)