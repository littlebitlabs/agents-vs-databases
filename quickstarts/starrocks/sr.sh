#!/bin/bash
# Run the mysql client against StarRocks (managed or self-hosted). SQL comes from stdin.
# Usage: ./sr.sh [extra mysql args] < file.sql
# Env: SR_HOST, SR_USER, SR_PASSWORD, SR_PORT (default 9030),
#   SR_TLS (default off; "require" encrypts without checking the certificate, for an
#   endpoint reached by IP; "on" also verifies the certificate against the host name).
# The password travels in the MYSQL_PWD environment variable, never on a command line.
# Full-line "--" comments are dropped first: StarRocks 4.1 rejects a comment the
# mysql client sends on its own (ERROR 1064 ... Unexpected input '<EOF>').
# Uses a local `mysql` if there is one, otherwise the mysql:8.4 image through Docker.
set -euo pipefail
: "${SR_HOST:?set SR_HOST}" "${SR_USER:?set SR_USER}" "${SR_PASSWORD?set SR_PASSWORD}"
export MYSQL_PWD="$SR_PASSWORD"
HOST="$SR_HOST"

if command -v mysql >/dev/null; then
  RUN=(mysql); CA="${SR_CA:-/etc/ssl/cert.pem}"
else
  RUN=(docker run --rm -i -e MYSQL_PWD mysql:8.4 mysql); CA=/etc/pki/tls/certs/ca-bundle.crt
  case "$HOST" in 127.0.0.1|localhost) HOST=host.docker.internal ;; esac
fi
TLS=(--ssl-mode=DISABLED)
case "${SR_TLS:-off}" in
  on) TLS=(--ssl-mode=VERIFY_IDENTITY "--ssl-ca=$CA") ;;
  require) TLS=(--ssl-mode=REQUIRED) ;;
esac

grep -v '^[[:space:]]*--' | "${RUN[@]}" --host="$HOST" --port="${SR_PORT:-9030}" --user="$SR_USER" \
  "${TLS[@]}" --default-character-set=utf8mb4 --table "$@"
