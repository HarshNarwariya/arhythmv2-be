#!/usr/bin/env bash
# Migrate Hyakutake albums/media from hykutake-db.sqlite3 into backend/db.sqlite3.
# Run from the repository root or from backend/.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ ! -d .venv ]]; then
  echo "Missing .venv — create it first: python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt"
  exit 1
fi

# shellcheck disable=SC1091
source .venv/bin/activate

LEGACY_DB="${LEGACY_DB:-$ROOT/../hykutake-db.sqlite3}"

python manage.py migrate
python manage.py migrate_hykutake_legacy_data --source "$LEGACY_DB" --clear "$@"

echo ""
echo "Hyakutake albums and media are available under the Hyakutake section in Django admin."