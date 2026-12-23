"""
Copy Hyakutake album/media rows from hykutake-db.sqlite3 (content_* tables).

Typical workflow (from backend/):

  python manage.py migrate
  python manage.py migrate_hykutake_legacy_data --source ../hykutake-db.sqlite3 --clear
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import connection, transaction

from hyakutake.models import Album, Media

# Target table -> legacy source table (same columns).
TABLE_MAP: tuple[tuple[str, str], ...] = (
    ("hyakutake_album", "content_album"),
    ("hyakutake_media", "content_media"),
)

TARGET_TABLES = tuple(target for target, _ in TABLE_MAP)


class Command(BaseCommand):
    help = (
        "Migrate Hyakutake albums and media from a legacy SQLite file "
        "(content_album, content_media) into db.sqlite3."
    )

    def add_arguments(self, parser):
        default_source = settings.BASE_DIR.parent / "hykutake-db.sqlite3"
        parser.add_argument(
            "--source",
            type=str,
            default=str(default_source),
            help="Path to legacy SQLite database (default: ../hykutake-db.sqlite3).",
        )
        parser.add_argument(
            "--clear",
            action="store_true",
            help="Delete existing Hyakutake rows in the target database before copying.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Only report legacy row counts; do not write to the target database.",
        )

    def handle(self, *args, **options):
        source_path = Path(options["source"]).resolve()
        if not source_path.is_file():
            raise CommandError(f"Legacy database not found: {source_path}")

        source_counts = self._count_legacy_rows(source_path)
        self.stdout.write("Legacy database row counts:")
        for _target, legacy_table in TABLE_MAP:
            self.stdout.write(f"  {legacy_table}: {source_counts.get(legacy_table, 0)}")

        if options["dry_run"]:
            self.stdout.write(self.style.SUCCESS("Dry run complete (no changes made)."))
            return

        if options["clear"]:
            self._clear_hyakutake_tables()

        target_before = self._count_target_tables()
        if any(target_before.values()):
            raise CommandError(
                "Target Hyakutake tables are not empty. Re-run with --clear to replace data."
            )

        self._copy_from_legacy(source_path)
        self._reset_sqlite_sequences()

        target_after = self._count_target_tables()
        self.stdout.write("\nTarget database row counts after migration:")
        mismatches = []
        for target_table, legacy_table in TABLE_MAP:
            legacy_n = source_counts.get(legacy_table, 0)
            target_n = target_after.get(target_table, 0)
            self.stdout.write(f"  {target_table}: {target_n}")
            if legacy_n != target_n:
                mismatches.append(
                    f"{target_table} (legacy={legacy_n}, target={target_n})"
                )

        if mismatches:
            raise CommandError(
                "Row count mismatch after migration: " + ", ".join(mismatches)
            )

        self.stdout.write(self.style.SUCCESS("Hyakutake legacy data migration completed."))

    def _count_legacy_rows(self, db_path: Path) -> dict[str, int]:
        counts: dict[str, int] = {}
        legacy_tables = {legacy for _, legacy in TABLE_MAP}
        conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
        try:
            for table in legacy_tables:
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
            for table in TARGET_TABLES:
                cursor.execute(f'SELECT COUNT(*) FROM "{table}"')
                counts[table] = cursor.fetchone()[0]
        return counts

    @transaction.atomic
    def _clear_hyakutake_tables(self):
        self.stdout.write("Clearing existing Hyakutake data...")
        Media.objects.all().delete()
        Album.objects.all().delete()

    def _copy_from_legacy(self, source_path: Path):
        self.stdout.write(f"Copying data from {source_path} ...")
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA foreign_keys = OFF")
            try:
                escaped_path = str(source_path).replace("'", "''")
                cursor.execute(f"ATTACH DATABASE '{escaped_path}' AS legacy")
                for target_table, legacy_table in TABLE_MAP:
                    columns = self._table_columns(cursor, "main", target_table)
                    self._assert_columns_match(cursor, target_table, legacy_table, columns)
                    column_list = ", ".join(f'"{name}"' for name in columns)
                    cursor.execute(
                        f'INSERT INTO main."{target_table}" ({column_list}) '
                        f'SELECT {column_list} FROM legacy."{legacy_table}"'
                    )
                    inserted = cursor.rowcount
                    self.stdout.write(
                        f"  {legacy_table} → {target_table}: "
                        f"copied {inserted if inserted != -1 else '?'} rows"
                    )
                cursor.execute("DETACH DATABASE legacy")
            finally:
                cursor.execute("PRAGMA foreign_keys = ON")

    def _table_columns(self, cursor, schema: str, table: str) -> list[str]:
        cursor.execute(f'PRAGMA {schema}.table_info("{table}")')
        return [row[1] for row in cursor.fetchall()]

    def _assert_columns_match(
        self,
        cursor,
        target_table: str,
        legacy_table: str,
        main_cols: list[str],
    ):
        legacy_cols = self._table_columns(cursor, "legacy", legacy_table)
        if set(main_cols) != set(legacy_cols):
            raise CommandError(
                f'Column mismatch for "{target_table}" ← "{legacy_table}".\n'
                f"  target: {main_cols}\n"
                f"  legacy: {legacy_cols}\n"
                "Run `python manage.py migrate` so the target schema matches the legacy dump."
            )

    def _reset_sqlite_sequences(self):
        with connection.cursor() as cursor:
            for table in TARGET_TABLES:
                cursor.execute(f'SELECT COALESCE(MAX(id), 0) FROM "{table}"')
                max_id = cursor.fetchone()[0]
                cursor.execute(f'DELETE FROM sqlite_sequence WHERE name = "{table}"')
                if max_id:
                    cursor.execute(
                        "INSERT INTO sqlite_sequence (name, seq) VALUES (%s, %s)",
                        [table, max_id],
                    )