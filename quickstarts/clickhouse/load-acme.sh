#!/bin/bash
# Load the Acme HR dataset into ClickHouse (Cloud or self-hosted) over HTTP(S).
# Reads CLICKHOUSE_HOST/PORT/USER/PASSWORD from the environment.
# Usage: ./load-acme.sh [sql-dir]   (default: ./sql)
# Note: re-running appends the rows again (MergeTree does not de-duplicate);
# DROP DATABASE acme first for a clean reload.
set -euo pipefail
: "${CLICKHOUSE_HOST:?set CLICKHOUSE_HOST}" "${CLICKHOUSE_USER:?set CLICKHOUSE_USER}" "${CLICKHOUSE_PASSWORD:?set CLICKHOUSE_PASSWORD}"
PORT="${CLICKHOUSE_PORT:-8443}"
SCHEME="https"; [ "$PORT" = "8123" ] && SCHEME="http"
URL="$SCHEME://$CLICKHOUSE_HOST:$PORT"
DIR="${1:-sql}"

# The password goes to curl through a config on a pipe, never on the command line,
# so it does not show up in `ps` or shell history. printf is a shell builtin: no process argv.
ch() {
  local u="${CLICKHOUSE_USER//\\/\\\\}" p="${CLICKHOUSE_PASSWORD//\\/\\\\}"
  u="${u//\"/\\\"}"; p="${p//\"/\\\"}"
  curl -K <(printf 'user = "%s:%s"\n' "$u" "$p") "$@"
}

for f in "$DIR"/*.sql; do
  printf '%-40s' "$(basename "$f")"
  code=$(ch -sS -o /tmp/ch-load-out -w '%{http_code}' --data-binary @"$f" "$URL")
  if [ "$code" != 200 ]; then
    echo "FAILED ($code)"; cat /tmp/ch-load-out; exit 1
  fi
  echo "OK"
done

ch -sS --data-binary \
  "SELECT table, sum(rows) AS rows FROM system.parts WHERE database='acme' AND active GROUP BY table ORDER BY table FORMAT PrettyCompact" \
  "$URL"
