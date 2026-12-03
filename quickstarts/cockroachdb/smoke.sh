#!/bin/bash
# Replay the demo's curl sequence against a Minimal Core with CockroachDB registered.
# Usage: ./smoke.sh <open|locked> [headers-file]
#   open   -> department and salary both answer 200
#   locked -> after the table-wide read lock on salary: salary answers 403, department still 200
# Env: CORE (default http://localhost:3045), ORG (acme), PROJECT (hrd), CODE (pg: CockroachDB connects as Postgres), DB (acme_crdb)
# The token lives in the headers file (one line: "LB-Access-Token: <token>"), never on the command line.
set -uo pipefail
MODE="${1:?usage: smoke.sh <open|locked> [headers-file]}"
HDR="${2:-headers.txt}"
CORE="${CORE:-http://localhost:3045}"
BASE="$CORE/minimal/api/rest/auto/v1/${ORG:-acme}/${PROJECT:-hrd}/${CODE:-pg}/${DB:-acme_crdb}"

fail=0
get() { # expected-status table query
  local want="$1" url="$BASE/$2?$3" out code
  echo "\$ curl -H \"LB-Access-Token: \$TOKEN\" \"$url\""
  out=$(curl -sS -m 30 -H @"$HDR" -w '\n%{http_code}' "$url")
  code="${out##*$'\n'}"; echo "${out%$'\n'*}" | head -c 600; echo; echo "HTTP $code"; echo
  [ "$code" = "$want" ] || { echo "UNEXPECTED: wanted $want"; fail=1; }
}

SAL=200; [ "$MODE" = locked ] && SAL=403
get 200  department 'pg=0&ps=3&oy=id.as'
get $SAL salary     'pg=0&ps=3&oy=id.as&fc=id,employee_id,amount,currency'
exit $fail
