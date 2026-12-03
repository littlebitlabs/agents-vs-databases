#!/bin/bash
# Run psql against CockroachDB (Cloud or self-hosted). SQL comes from stdin.
# Usage: ./crdb.sh [extra psql args] < file.sql
# Env: CRDB_HOST, CRDB_USER, CRDB_PASSWORD, CRDB_PORT (default 26257),
#   CRDB_DATABASE (default acme_crdb),
#   CRDB_CA (path to a root certificate; without it the system trust store verifies the
#     server — CockroachDB Cloud's CA is publicly signed, so no download is needed),
#   CRDB_TLS ("off" only for a local --insecure cluster; anything else is verify-full).
# The password travels in the PGPASSWORD environment variable, never on a command line.
# Uses a local `psql` if it can (sslrootcert=system needs libpq 16+),
# otherwise the postgres:16-alpine image through Docker.
set -euo pipefail
: "${CRDB_HOST:?set CRDB_HOST}" "${CRDB_USER:?set CRDB_USER}" "${CRDB_PASSWORD?set CRDB_PASSWORD}"
export PGPASSWORD="$CRDB_PASSWORD" PGHOST="$CRDB_HOST" PGPORT="${CRDB_PORT:-26257}" PGUSER="$CRDB_USER"
export PGDATABASE="${CRDB_DATABASE:-acme_crdb}" PGCONNECT_TIMEOUT=15 PGCLIENTENCODING=UTF8

if [ "${CRDB_TLS:-on}" = off ]; then export PGSSLMODE=disable
else export PGSSLMODE=verify-full PGSSLROOTCERT="${CRDB_CA:-system}"; fi

# A local psql works unless the system trust store is needed and libpq is older than 16.
use_local=no
if command -v psql >/dev/null; then
  use_local=yes
  if [ "${PGSSLROOTCERT:-}" = system ]; then
    v=$(psql --version | sed -E 's/[^0-9]*([0-9]+).*/\1/')
    [ "$v" -ge 16 ] || use_local=no
  fi
fi

if [ $use_local = yes ]; then RUN=(psql)
else
  RUN=(docker run --rm -i --network host -e PGPASSWORD -e PGHOST -e PGPORT -e PGUSER -e PGDATABASE
       -e PGSSLMODE -e PGCONNECT_TIMEOUT -e PGCLIENTENCODING)
  [ -n "${CRDB_CA:-}" ] && RUN+=(-v "$CRDB_CA:/root.crt:ro" -e PGSSLROOTCERT=/root.crt)
  [ -z "${CRDB_CA:-}" ] && [ "$PGSSLMODE" != disable ] && RUN+=(-e PGSSLROOTCERT)
  RUN+=(postgres:16-alpine psql)
fi

exec "${RUN[@]}" -X -q -v ON_ERROR_STOP=1 "$@"
