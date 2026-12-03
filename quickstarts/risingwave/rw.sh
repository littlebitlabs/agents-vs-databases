#!/bin/bash
# Run psql against RisingWave (Cloud or self-hosted). SQL comes from stdin.
# Usage: ./rw.sh [extra psql args] < file.sql
# Env: RW_HOST, RW_USER, RW_PASSWORD, RW_PORT (default 4566), RW_DB (default acme),
#   RW_SSLMODE (default require; "disable" only for a local RisingWave without TLS).
# The password travels in the PGPASSWORD environment variable, never on a command line.
# Uses a local `psql` if there is one, otherwise the postgres:16-alpine image through Docker.
set -euo pipefail
: "${RW_HOST:?set RW_HOST}" "${RW_USER:?set RW_USER}" "${RW_PASSWORD?set RW_PASSWORD}"
export PGPASSWORD="$RW_PASSWORD" PGSSLMODE="${RW_SSLMODE:-require}"

RUN=(psql)
command -v psql >/dev/null || RUN=(docker run --rm -i -e PGPASSWORD -e PGSSLMODE postgres:16-alpine psql)

exec "${RUN[@]}" --host="$RW_HOST" --port="${RW_PORT:-4566}" --username="$RW_USER" \
  --dbname="${RW_DB:-acme}" --no-psqlrc --quiet -v ON_ERROR_STOP=1 "$@"
