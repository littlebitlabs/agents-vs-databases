#!/bin/bash
# Load the Acme HR dataset into TimescaleDB (Tiger Cloud or self-hosted), turn attendance
# into a hypertable, and print the row counts.
# Connection settings: see tsdb.sh. Usage: ./load-acme.sh [sql-dir]   (default: ./sql)
# Safe to re-run: 00-reset.sql and the dataset file drop and recreate everything.
set -euo pipefail
cd "$(dirname "$0")"
DIR="${1:-sql}"
# Hide NOTICE and WARNING lines (the "does not exist, skipping" notes of a first run); errors still show.
export PGOPTIONS="-c client_min_messages=error"

for f in "$DIR"/*.sql; do
  printf '%-32s' "$(basename "$f")"
  ./tsdb.sh < "$f" >/dev/null && echo OK || { echo FAILED; exit 1; }
done

./tsdb.sh < queries/version.sql
./tsdb.sh < queries/counts.sql
