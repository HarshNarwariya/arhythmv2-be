from __future__ import annotations

import logging
import secrets
import threading
from datetime import timedelta

from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.utils import timezone

from accounts.models import EmailOTP
from accounts.services.email_service import send_otp_email

logger = logging.getLogger(__name__)


class OTPError(Exception):
    def __init__(self, message: str, code: str = "otp_error"):
        self.message = message
        self.code = code
        super().__init__(message)


def _generate_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def _purpose_label(purpose: str) -> str:
    return {
        EmailOTP.Purpose.REGISTER: "Registration",
        EmailOTP.Purpose.PASSWORD_RESET: "Password reset",
    }.get(purpose, "Verification")


def _send_otp_email_async(*, email: str, plain_code: str, purpose: str) -> None:
    def deliver() -> None:
        try:
            send_otp_email(
                to_email=email,
                otp_code=plain_code,
                purpose_label=_purpose_label(purpose),
            )
        except Exception:
            logger.exception("Failed to send OTP email to %s", email)

    def start_thread() -> None:
        threading.Thread(target=deliver, daemon=True).start()

    if transaction.get_connection().in_atomic_block:
        transaction.on_commit(start_thread)
    else:
        start_thread()


def issue_otp(*, email: str, purpose: str) -> None:
    EmailOTP.objects.filter(
        email__iexact=email,
        purpose=purpose,
        is_consumed=False,
    ).update(is_consumed=True)

    plain_code = _generate_code()
    expires_at = timezone.now() + timedelta(minutes=settings.OTP_EXPIRY_MINUTES)
    EmailOTP.objects.create(
        email=email.lower(),
        purpose=purpose,
        otp_hash=make_password(plain_code),
        expires_at=expires_at,
    )

    _send_otp_email_async(email=email, plain_code=plain_code, purpose=purpose)


def verify_otp(*, email: str, purpose: str, otp_code: str) -> None:
    record = (
        EmailOTP.objects.filter(
            email__iexact=email,
            purpose=purpose,
            is_consumed=False,
        )
        .order_by("-created_at")
        .first()
    )

    if not record:
        raise OTPError("No active verification code. Request a new one.", "otp_missing")

    if record.expires_at < timezone.now():
        record.is_consumed = True
        record.save(update_fields=["is_consumed"])
        raise OTPError("Verification code has expired.", "otp_expired")

    if record.attempts >= settings.OTP_MAX_ATTEMPTS:
        record.is_consumed = True
        record.save(update_fields=["is_consumed"])
        raise OTPError("Too many failed attempts. Request a new code.", "otp_locked")

    if not check_password(otp_code, record.otp_hash):
        record.attempts += 1
        record.save(update_fields=["attempts"])
        raise OTPError("Invalid verification code.", "otp_invalid")

    record.is_consumed = True
    record.save(update_fields=["is_consumed"])