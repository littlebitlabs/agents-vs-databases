#!/bin/bash
# Self-hosted hero beat: kill the node that holds a range's lease, run the same query, watch the lease move.
# Needs the three-node cluster from docker-compose.yml. SQL goes through roach1, so roach1 is never the one killed.
# Usage: ./hero-failover.sh      Env: see crdb.sh; COMPOSE (default "docker compose")
set -euo pipefail
cd "$(dirname "$0")"
COMPOSE="${COMPOSE:-docker compose}"
status() { $COMPOSE exec -T roach1 ./cockroach node status --insecure --host=roach1:26257 --format=csv \
  | awk -F, '{print $1","$2","$NF}' | column -s, -t; }
run() { echo "\$ $1"; eval "$1"; echo; }

run "./crdb.sh < queries/leases.sql"
n=$(./crdb.sh -At -c "SELECT lease_holder FROM [SHOW RANGE FROM TABLE attendance FOR ROW (6504)]")
[ "$n" = 1 ] && n=$(./crdb.sh -At -c "SELECT lease_holder FROM [SHOW RANGE FROM TABLE attendance FOR ROW (1)]")
[ "$n" = 1 ] && { echo "every lease is on node 1: run ./crdb.sh < queries/split.sql first"; exit 1; }

run "$COMPOSE kill roach$n                 # no warning, no clean shutdown"
run "time ./crdb.sh < queries/hero.sql"
run "./crdb.sh < queries/leases.sql"
sleep 10
run "status                                    # node $n is no longer live"
run "$COMPOSE start roach$n"
