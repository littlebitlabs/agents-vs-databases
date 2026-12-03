#!/bin/bash
# Load the Acme HR dataset into CockroachDB (Cloud or self-hosted) and print the row counts.
# Connection settings: see crdb.sh. Usage: ./load-acme.sh [sql-dir]   (default: ./sql)
# Safe to re-run: 00-schema.sql drops and recreates the 8 tables.
set -euo pipefail
cd "$(dirname "$0")"
DIR="${1:-sql}"
DB="${CRDB_DATABASE:-acme_crdb}"

# The database is created from the one every CockroachDB cluster starts with (defaultdb).
CRDB_DATABASE="${CRDB_ADMIN_DATABASE:-defaultdb}" ./crdb.sh -c "CREATE DATABASE IF NOT EXISTS $DB"

for f in "$DIR"/*.sql; do
  printf '%-32s' "$(basename "$f")"
  ./crdb.sh -o /dev/null < "$f" && echo OK || { echo FAILED; exit 1; }
done

./crdb.sh < queries/counts.sql
