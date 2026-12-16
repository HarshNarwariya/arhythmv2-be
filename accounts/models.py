from django.conf import settings
from django.db import models


class GenderChoices(models.TextChoices):
    MAN = "man", "Man"
    WOMAN = "woman", "Woman"
    NON_BINARY = "non_binary", "Non-binary"
    SOMETHING_ELSE = "something_else", "Something else"
    PREFER_NOT_TO_SAY = "prefer_not_to_say", "Prefer not to say"


class PendingRegistration(models.Model):
    """Holds signup data until email OTP is verified."""

    username = models.CharField(max_length=150, unique=True)
    email = models.EmailField(unique=True)
    password = models.CharField(max_length=128)
    display_name = models.CharField(max_length=255)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=32, choices=GenderChoices.choices)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"{self.email} (pending)"


class UserProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    display_name = models.CharField(max_length=255)
    date_of_birth = models.DateField()
    gender = models.CharField(max_length=32, choices=GenderChoices.choices)

    def __str__(self) -> str:
        return f"Profile({self.user_id})"


class EmailOTP(models.Model):
    class Purpose(models.TextChoices):
        REGISTER = "register", "Registration"
        PASSWORD_RESET = "password_reset", "Password reset"

    email = models.EmailField(db_index=True)
    purpose = models.CharField(max_length=32, choices=Purpose.choices)
    otp_hash = models.CharField(max_length=128)
    expires_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)
    is_consumed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["email", "purpose", "is_consumed"]),
        ]

    def __str__(self) -> str:
        return f"{self.email} ({self.purpose})"