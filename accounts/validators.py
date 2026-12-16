import re

from django.core.exceptions import ValidationError


PASSWORD_SPECIAL_CHARS = r'#?!@$%^&*\-_+=\[\]{}(),.:;<>|/~`"\'\\'


def validate_signup_password(password: str) -> None:
    errors = []
    if len(password) < 10:
        errors.append("Password must be at least 10 characters.")
    if not re.search(r"[A-Za-z]", password):
        errors.append("Password must contain at least 1 letter.")
    if not (re.search(r"\d", password) or re.search(rf"[{PASSWORD_SPECIAL_CHARS}]", password)):
        errors.append("Password must contain at least 1 number or special character.")
    if errors:
        raise ValidationError(errors)