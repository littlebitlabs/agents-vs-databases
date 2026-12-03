#!/bin/bash
# Run psql against TimescaleDB (Tiger Cloud or self-hosted). SQL comes from stdin.
# Usage: ./tsdb.sh [extra psql args] < file.sql
# Env: TSDB_HOST, TSDB_USER, TSDB_PASSWORD, TSDB_PORT (default 5432),
#   TSDB_DB (default tsdb), TSDB_SSLMODE (default require; "disable" only for a local container).
# The password travels in the PGPASSWORD environment variable, never on a command line.
# Uses a local `psql` if there is one, otherwise the postgres:17 image through Docker.
set -euo pipefail
: "${TSDB_HOST:?set TSDB_HOST}" "${TSDB_USER:?set TSDB_USER}" "${TSDB_PASSWORD:?set TSDB_PASSWORD}"
export PGPASSWORD="$TSDB_PASSWORD" PGSSLMODE="${TSDB_SSLMODE:-require}"

RUN=(psql)
command -v psql >/dev/null || RUN=(docker run --rm -i --network host -e PGPASSWORD -e PGSSLMODE postgres:17 psql)

exec "${RUN[@]}" -X -q -v ON_ERROR_STOP=1 --host="$TSDB_HOST" --port="${TSDB_PORT:-5432}" \
  --username="$TSDB_USER" --dbname="${TSDB_DB:-tsdb}" "$@"
