#!/bin/bash
# Load the Acme HR dataset into StarRocks and print the row counts.
# Connection settings: see sr.sh. Usage: ./load-acme.sh [sql-dir]   (default: ./sql)
# Safe to re-run: 00-schema.sql drops and recreates the 8 tables.
set -euo pipefail
cd "$(dirname "$0")"
DIR="${1:-sql}"

for f in "$DIR"/*.sql; do
  printf '%-32s' "$(basename "$f")"
  ./sr.sh < "$f" >/dev/null && echo OK || { echo FAILED; exit 1; }
done

./sr.sh < queries/counts.sql
