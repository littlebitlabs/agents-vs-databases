#!/bin/bash
# Load the Acme HR dataset into RisingWave (Cloud or self-hosted) and print the row counts.
# Connection settings: see rw.sh. Usage: ./load-acme.sh [sql-dir]   (default: ./sql)
# Safe to re-run: 00-schema.sql drops and recreates the 8 tables ("does not exist, skipping" notices are hidden).
set -euo pipefail
cd "$(dirname "$0")"
DIR="${1:-sql}"
DB="${RW_DB:-acme}"

# The database is created from the one every RisingWave starts with (dev).
RW_DB="${RW_ADMIN_DB:-dev}" ./rw.sh -c "CREATE DATABASE IF NOT EXISTS $DB" 2>/dev/null

for f in "$DIR"/*.sql; do
  printf '%-32s' "$(basename "$f")"
  ./rw.sh < "$f" 2> >(grep -v "^NOTICE" >&2) && echo OK || { echo FAILED; exit 1; }
done

./rw.sh < queries/counts.sql
