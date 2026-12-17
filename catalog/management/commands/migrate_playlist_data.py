"""
Import playlists from a legacy SQLite dump (db.playlist.sqlite3) into db.sqlite3.

All playlists are assigned to one ARHYTHM user (default: harsh.narwariya11@gmail.com).
Legacy `user_id` values in the dump are ignored.

Typical workflow (from backend/):

  python manage.py migrate
  python manage.py migrate_playlist_data --source db.playlist.sqlite3 --clear
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

PLAYLIST_TABLES = (
    "songs_playlist",
    "songs_playlistsong",
)

DEFAULT_OWNER_EMAIL = "harsh.narwariya11@gmail.com"


class Command(BaseCommand):
    help = (
        "Migrate songs_playlist and songs_playlistsong from a legacy SQLite file "
        "into the project database."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            type=str,
            default=str(settings.BASE_DIR / "db.playlist.sqlite3"),
            help="Path to legacy playlist SQLite (default: backend/db.playlist.sqlite3).",
        )
        parser.add_argument(
            "--owner-email",
            type=str,
            default=DEFAULT_OWNER_EMAIL,
            help=f"Email of the user who will own all imported playlists (default: {DEFAULT_OWNER_EMAIL}).",
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing playlist rows before copying.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Report counts only; do not write to the target database.",
        )

    def handle(self, *args, **options):
        source_path = Path(options["source"]).resolve()
        if not source_path.is_file():
            raise CommandError(f"Legacy playlist database not found: {source_path}")

        owner = self._resolve_owner(options["owner_email"])

        source_counts = self._count_rows(source_path)
        self.stdout.write("Legacy playlist database row counts:")
        for table in PLAYLIST_TABLES:
            self.stdout.write(f"  {table}: {source_counts.get(table, 0)}")

        if options["dry_run"]:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Dry run complete. Playlists would be owned by user id={owner.pk} ({owner.email})."
                )
            )
            return

        target_before = self._count_target_tables()
        if any(target_before.values()):
            if not options["clear"]:
                raise CommandError(
                    "Target playlist tables are not empty. Re-run with --clear to replace data."
                )
            self._clear_playlist_tables()

        self._copy_from_legacy(source_path, owner.pk)
        self._reset_sqlite_sequences()

        target_after = self._count_target_tables()
        self.stdout.write("\nTarget database row counts after migration:")
        mismatches = []
        for table in PLAYLIST_TABLES:
            legacy_n = source_counts.get(table, 0)
            target_n = target_after.get(table, 0)
            self.stdout.write(f"  {table}: {target_n}")
            if legacy_n != target_n:
                mismatches.append(f"{table} (legacy={legacy_n}, target={target_n})")

        if mismatches:
            raise CommandError(
                "Row count mismatch after migration: " + ", ".join(mismatches)
            )

        self.stdout.write(
            self.style.SUCCESS(
                f"Playlist migration completed ({source_counts.get('songs_playlist', 0)} playlists "
                f"for {owner.email})."
            )
        )

    def _resolve_owner(self, email: str):
        User = get_user_model()
        owner = User.objects.filter(email__iexact=email.strip()).first()
        if owner is None:
            raise CommandError(
                f"No user found with email {email!r}. Create the account first, then re-run."
            )
        return owner

    def _count_rows(self, db_path: Path) -> dict[str, int]:
        counts: dict[str, int] = {}
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            for table in PLAYLIST_TABLES:
                row = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()
                counts[table] = row[0] if row else 0
        finally:
            conn.close()
        return counts

    def _count_target_tables(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        with connection.cursor() as cursor:
            for table in PLAYLIST_TABLES:
                cursor.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=%s",
                    [table],
                )
                if cursor.fetchone() is None:
                    counts[table] = 0
                    continue
                cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
                counts[table] = cursor.fetchone()[0]
        return counts

    @transaction.atomic
    def _clear_playlist_tables(self):
        self.stdout.write("Clearing existing playlist data...")
        with connection.cursor() as cursor:
            cursor.execute('DELETE FROM "songs_playlistsong"')
            cursor.execute('DELETE FROM "songs_playlist"')

    def _copy_from_legacy(self, source_path: Path, owner_user_id: int):
        self.stdout.write(f"Copying playlists from {source_path} ...")
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA foreign_keys = OFF")
            try:
                escaped_path = str(source_path).replace("'", "''")
                cursor.execute(f"ATTACH DATABASE '{escaped_path}' AS legacy")

                cursor.execute(
                    """
                    INSERT INTO main."songs_playlist"
                        (id, name, privacy_type, created_at, updated_at, user_id)
                    SELECT
                        id, name, privacy_type, created_at, updated_at, %s
                    FROM legacy."songs_playlist"
                    """,
                    [owner_user_id],
                )
                playlists_copied = cursor.rowcount
                self.stdout.write(
                    f"  songs_playlist: copied {playlists_copied if playlists_copied != -1 else '?'} rows "
                    f"(user_id={owner_user_id})"
                )

                cursor.execute(
                    """
                    INSERT INTO main."songs_playlistsong" (id, playlist_id, song_id)
                    SELECT id, playlist_id, song_id
                    FROM legacy."songs_playlistsong"
                    """
                )
                links_copied = cursor.rowcount
                self.stdout.write(
                    f"  songs_playlistsong: copied {links_copied if links_copied != -1 else '?'} rows"
                )

                cursor.execute("DETACH DATABASE legacy")
            finally:
                cursor.execute("PRAGMA foreign_keys = ON")

    def _reset_sqlite_sequences(self):
        with connection.cursor() as cursor:
            for table in PLAYLIST_TABLES:
                cursor.execute(f'SELECT COALESCE(MAX(id), 0) FROM "{table}"')
                max_id = cursor.fetchone()[0]
                cursor.execute('DELETE FROM sqlite_sequence WHERE name = %s', [table])
                if max_id:
                    cursor.execute(
                        "INSERT INTO sqlite_sequence (name, seq) VALUES (%s, %s)",
                        [table, max_id],
                    )