#!/bin/bash
# Run a Postgres client against YugabyteDB's YSQL API (Aeon or self-hosted). SQL comes from stdin.
# Usage: ./ysql.sh [extra psql args] < file.sql
# Env: YB_HOST, YB_USER, YB_PASSWORD, YB_PORT (default 5433), YB_DATABASE (default acme),
#   YB_CA (path to the cluster's root.crt: turns on sslmode=verify-full; YugabyteDB Aeon needs it),
#   YB_TLS (default on; "off" only for a local cluster without TLS).
# The password travels in the PGPASSWORD environment variable, never on a command line.
# Uses a local `ysqlsh` or `psql` if there is one, otherwise the YugabyteDB image through Docker.
set -euo pipefail
: "${YB_HOST:?set YB_HOST}" "${YB_USER:?set YB_USER}" "${YB_PASSWORD?set YB_PASSWORD}"
export PGPASSWORD="$YB_PASSWORD" PGHOST="$YB_HOST" PGPORT="${YB_PORT:-5433}" PGUSER="$YB_USER"
export PGDATABASE="${YB_DATABASE:-acme}" PGCONNECT_TIMEOUT=15 PGCLIENTENCODING=UTF8

export PGSSLMODE=require
[ -n "${YB_CA:-}" ] && export PGSSLMODE=verify-full PGSSLROOTCERT="$YB_CA"
[ "${YB_TLS:-on}" = off ] && export PGSSLMODE=disable

if command -v ysqlsh >/dev/null; then RUN=(ysqlsh)
elif command -v psql >/dev/null; then RUN=(psql)
else
  RUN=(docker run --rm -i --network host -e PGPASSWORD -e PGHOST -e PGPORT -e PGUSER -e PGDATABASE
       -e PGSSLMODE -e PGCONNECT_TIMEOUT -e PGCLIENTENCODING)
  [ -n "${YB_CA:-}" ] && RUN+=(-v "$YB_CA:/root.crt:ro" -e PGSSLROOTCERT=/root.crt)
  RUN+=(yugabytedb/yugabyte:2026.1.3.1-b6 bin/ysqlsh)
fi

exec "${RUN[@]}" -X -q -v ON_ERROR_STOP=1 "$@"
