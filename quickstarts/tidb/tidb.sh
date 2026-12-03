#!/bin/bash
# Run the mysql client against TiDB (Cloud or self-hosted). SQL comes from stdin.
# Usage: ./tidb.sh [extra mysql args] < file.sql
# Env: TIDB_HOST, TIDB_USER, TIDB_PASSWORD, TIDB_PORT (default 4000),
#   TIDB_TLS (default on; "off" only for a local TiDB without TLS).
# The password travels in the MYSQL_PWD environment variable, never on a command line.
# Uses a local `mysql` if there is one, otherwise the mysql:8.4 image through Docker.
set -euo pipefail
: "${TIDB_HOST:?set TIDB_HOST}" "${TIDB_USER:?set TIDB_USER}" "${TIDB_PASSWORD?set TIDB_PASSWORD}"
export MYSQL_PWD="$TIDB_PASSWORD"

if command -v mysql >/dev/null; then
  RUN=(mysql); CA="${TIDB_CA:-/etc/ssl/cert.pem}"
else
  RUN=(docker run --rm -i -e MYSQL_PWD mysql:8.4 mysql); CA=/etc/pki/tls/certs/ca-bundle.crt
fi
TLS=(--ssl-mode=VERIFY_IDENTITY "--ssl-ca=$CA")
[ "${TIDB_TLS:-on}" = off ] && TLS=(--ssl-mode=DISABLED)

exec "${RUN[@]}" --host="$TIDB_HOST" --port="${TIDB_PORT:-4000}" --user="$TIDB_USER" \
  "${TLS[@]}" --default-character-set=utf8mb4 --table "$@"
