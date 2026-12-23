from django.conf import settings
from django.core.mail import send_mail


def send_otp_email(*, to_email: str, otp_code: str, purpose_label: str) -> None:
    subject = f"ARhythm — {purpose_label} code"
    message = (
        f"Your verification code is: {otp_code}\n\n"
        f"This code expires in {settings.OTP_EXPIRY_MINUTES} minutes.\n"
        "If you did not request this, you can ignore this email."
    )
    send_mail(
        subject=subject,
        message=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[to_email],
        fail_silently=False,
    )