#!/bin/bash
# Load the Acme HR dataset into YugabyteDB (Aeon or self-hosted) and print the row counts.
# Connection settings: see ysql.sh. Usage: ./load-acme.sh [sql-dir]   (default: ./sql)
# Safe to re-run: 00-schema.sql drops and recreates the 8 tables.
set -euo pipefail
cd "$(dirname "$0")"
DIR="${1:-sql}"
DB="${YB_DATABASE:-acme}"

# The database is created once, colocated: small tables then share one tablet.
exists=$(YB_DATABASE="${YB_ADMIN_DATABASE:-yugabyte}" ./ysql.sh -At \
  -c "SELECT 1 FROM pg_database WHERE datname = '$DB'")
if [ "$exists" != 1 ]; then
  printf '%-32s' "create database $DB"
  YB_DATABASE="${YB_ADMIN_DATABASE:-yugabyte}" ./ysql.sh \
    -c "CREATE DATABASE $DB WITH COLOCATION = true" && echo OK
fi

for f in "$DIR"/*.sql; do
  printf '%-32s' "$(basename "$f")"
  ./ysql.sh -o /dev/null < "$f" && echo OK || { echo FAILED; exit 1; }
done

./ysql.sh < queries/counts.sql
