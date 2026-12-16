"""
Copy catalog rows from a legacy SQLite dump into the project database.

Typical workflow (from backend/):

  python manage.py migrate
  python manage.py migrate_legacy_data --source db-copy.sqlite3 --clear
  python manage.py create_superadmin --password 'your-password'
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from catalog.models import (
    Actor,
    Album,
    AlbumActor,
    Artist,
    Language,
    Song,
    SongArtist,
    SongLanguage,
)

# Insert order respects foreign keys.
TABLES_IN_ORDER = (
    "language_language",
    "artist_artist",
    "actor_actor",
    "album_album",
    "song_song",
    "song_song_artists",
    "song_song_languages",
    "album_album_actors",
)

class Command(BaseCommand):
    help = "Migrate catalog data from a legacy SQLite file into db.sqlite3."

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            type=str,
            default=str(settings.BASE_DIR / "db-copy.sqlite3"),
            help="Path to legacy SQLite database (default: backend/db-copy.sqlite3).",
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing catalog rows in the target database before copying.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only report source row counts; do not write to the target database.",
        )

    def handle(self, *args, **options):
        source_path = Path(options["source"]).resolve()
        if not source_path.is_file():
            raise CommandError(f"Legacy database not found: {source_path}")

        source_counts = self._count_rows(source_path)
        self.stdout.write("Legacy database row counts:")
        for table in TABLES_IN_ORDER:
            self.stdout.write(f"  {table}: {source_counts.get(table, 0)}")

        if options["dry_run"]:
            self.stdout.write(self.style.SUCCESS("Dry run complete (no changes made)."))
            return

        if options["clear"]:
            self._clear_catalog_tables()

        target_before = self._count_target_tables()
        if any(target_before.values()):
            raise CommandError(
                "Target catalog tables are not empty. Re-run with --clear to replace data."
            )

        self._copy_from_legacy(source_path)
        self._reset_sqlite_sequences()

        target_after = self._count_target_tables()
        self.stdout.write("\nTarget database row counts after migration:")
        mismatches = []
        for table in TABLES_IN_ORDER:
            legacy_n = source_counts.get(table, 0)
            target_n = target_after.get(table, 0)
            self.stdout.write(f"  {table}: {target_n}")
            if legacy_n != target_n:
                mismatches.append(f"{table} (legacy={legacy_n}, target={target_n})")

        if mismatches:
            raise CommandError(
                "Row count mismatch after migration: " + ", ".join(mismatches)
            )

        self.stdout.write(self.style.SUCCESS("Legacy data migration completed successfully."))

    def _count_rows(self, db_path: Path) -> dict[str, int]:
        counts: dict[str, int] = {}
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            for table in TABLES_IN_ORDER:
                try:
                    row = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()
                    counts[table] = row[0] if row else 0
                except sqlite3.Error:
                    counts[table] = 0
        finally:
            conn.close()
        return counts

    def _count_target_tables(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        with connection.cursor() as cursor:
            for table in TABLES_IN_ORDER:
                cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
                counts[table] = cursor.fetchone()[0]
        return counts

    @transaction.atomic
    def _clear_catalog_tables(self):
        self.stdout.write("Clearing existing catalog data...")
        # Child join tables and songs first.
        SongLanguage.objects.all().delete()
        SongArtist.objects.all().delete()
        AlbumActor.objects.all().delete()
        Song.objects.all().delete()
        Album.objects.all().delete()
        Artist.objects.all().delete()
        Actor.objects.all().delete()
        Language.objects.all().delete()

    def _copy_from_legacy(self, source_path: Path):
        self.stdout.write(f"Copying data from {source_path} ...")
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA foreign_keys = OFF")
            try:
                escaped_path = str(source_path).replace("'", "''")
                cursor.execute(f"ATTACH DATABASE '{escaped_path}' AS legacy")
                for table in TABLES_IN_ORDER:
                    columns = self._table_columns(cursor, "main", table)
                    self._assert_table_columns_match(cursor, table, columns)
                    column_list = ", ".join(f'"{name}"' for name in columns)
                    cursor.execute(
                        f'INSERT INTO main."{table}" ({column_list}) '
                        f'SELECT {column_list} FROM legacy."{table}"'
                    )
                    inserted = cursor.rowcount
                    self.stdout.write(
                        f"  {table}: copied {inserted if inserted != -1 else '?'} rows"
                    )
                cursor.execute("DETACH DATABASE legacy")
            finally:
                cursor.execute("PRAGMA foreign_keys = ON")

    def _table_columns(self, cursor, schema: str, table: str) -> list[str]:
        if table not in TABLES_IN_ORDER:
            raise CommandError(f"Unknown catalog table: {table}")
        cursor.execute(f'PRAGMA {schema}.table_info("{table}")')
        return [row[1] for row in cursor.fetchall()]

    def _assert_table_columns_match(self, cursor, table: str, main_cols: list[str]):
        legacy_cols = self._table_columns(cursor, "legacy", table)
        if set(main_cols) != set(legacy_cols):
            raise CommandError(
                f'Column mismatch for "{table}".\n'
                f"  main:   {main_cols}\n"
                f"  legacy: {legacy_cols}\n"
                "Run `python manage.py migrate` so the target schema matches the legacy dump."
            )

    def _reset_sqlite_sequences(self):
        with connection.cursor() as cursor:
            for table in TABLES_IN_ORDER:
                cursor.execute(f'SELECT COALESCE(MAX(id), 0) FROM "{table}"')
                max_id = cursor.fetchone()[0]
                cursor.execute(
                    f'DELETE FROM sqlite_sequence WHERE name = "{table}"'
                )
                if max_id:
                    cursor.execute(
                        "INSERT INTO sqlite_sequence (name, seq) VALUES (%s, %s)",
                        [table, max_id],
                    )