#!/usr/bin/env bash
# Migrate catalog data from backend/db-copy.sqlite3 into backend/db.sqlite3.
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

python manage.py migrate
python manage.py migrate_legacy_data --source db-copy.sqlite3 --clear "$@"

echo ""
echo "Create an admin user (if you have not already):"
echo "  python manage.py create_superadmin --username admin --email admin@localhost --password 'YOUR_PASSWORD'"