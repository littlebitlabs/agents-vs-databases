#!/bin/bash
# Load the Acme HR dataset into TiDB (Cloud or self-hosted) and print the row counts.
# Connection settings: see tidb.sh. Usage: ./load-acme.sh [sql-dir]   (default: ./sql)
# Safe to re-run: 00-schema.sql drops and recreates the 8 tables.
set -euo pipefail
cd "$(dirname "$0")"
DIR="${1:-sql}"

for f in "$DIR"/*.sql; do
  printf '%-32s' "$(basename "$f")"
  ./tidb.sh < "$f" && echo OK || { echo FAILED; exit 1; }
done

./tidb.sh < queries/counts.sql
