"""
Create a Django superuser for the admin panel (non-interactive).

  python manage.py create_superadmin --username admin --email admin@example.com --password 'secret'

Or set environment variables:

  DJANGO_SUPERUSER_USERNAME
  DJANGO_SUPERUSER_EMAIL
  DJANGO_SUPERUSER_PASSWORD
"""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create a superuser for Django admin (non-interactive)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--username",
            default=os.environ.get("DJANGO_SUPERUSER_USERNAME", "admin"),
        )
        parser.add_argument(
            "--email",
            default=os.environ.get("DJANGO_SUPERUSER_EMAIL", "admin@localhost"),
        )
        parser.add_argument(
            "--password",
            default=os.environ.get("DJANGO_SUPERUSER_PASSWORD"),
            help="Required unless DJANGO_SUPERUSER_PASSWORD is set.",
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Update password if the user already exists.",
        )

    def handle(self, *args, **options):
        username = options["username"]
        email = options["email"]
        password = options["password"]

        if not password:
            raise CommandError(
                "Password is required. Pass --password or set DJANGO_SUPERUSER_PASSWORD."
            )

        User = get_user_model()
        existing = User.objects.filter(username=username).first()

        if existing:
            if not options["force"]:
                self.stdout.write(
                    self.style.WARNING(
                        f'Superuser "{username}" already exists. Use --force to reset password.'
                    )
                )
                return
            existing.email = email
            existing.is_staff = True
            existing.is_superuser = True
            existing.set_password(password)
            existing.save()
            self.stdout.write(self.style.SUCCESS(f'Updated superuser "{username}".'))
            return

        User.objects.create_superuser(
            username=username,
            email=email,
            password=password,
        )
        self.stdout.write(self.style.SUCCESS(f'Created superuser "{username}".'))