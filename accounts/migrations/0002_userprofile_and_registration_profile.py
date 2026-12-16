import datetime

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def clear_pending_registrations(apps, schema_editor):
    PendingRegistration = apps.get_model("accounts", "PendingRegistration")
    PendingRegistration.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0001_initial"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(clear_pending_registrations, migrations.RunPython.noop),
        migrations.AddField(
            model_name="pendingregistration",
            name="display_name",
            field=models.CharField(default="", max_length=255),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="pendingregistration",
            name="date_of_birth",
            field=models.DateField(default=datetime.date(2000, 1, 1)),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="pendingregistration",
            name="gender",
            field=models.CharField(
                choices=[
                    ("man", "Man"),
                    ("woman", "Woman"),
                    ("non_binary", "Non-binary"),
                    ("something_else", "Something else"),
                    ("prefer_not_to_say", "Prefer not to say"),
                ],
                default="prefer_not_to_say",
                max_length=32,
            ),
            preserve_default=False,
        ),
        migrations.CreateModel(
            name="UserProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("display_name", models.CharField(max_length=255)),
                ("date_of_birth", models.DateField()),
                (
                    "gender",
                    models.CharField(
                        choices=[
                            ("man", "Man"),
                            ("woman", "Woman"),
                            ("non_binary", "Non-binary"),
                            ("something_else", "Something else"),
                            ("prefer_not_to_say", "Prefer not to say"),
                        ],
                        max_length=32,
                    ),
                ),
                (
                    "user",
                    models.OneToOneField(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="profile",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
        ),
    ]