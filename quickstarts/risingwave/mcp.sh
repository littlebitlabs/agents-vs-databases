#!/bin/bash
# MCP beat: the same table governance, through Minimal's MCP door (JSON-RPC over HTTP).
# Usage: ./mcp.sh [headers-file]
# The headers file holds one line, "LB-Access-Token: <token>": a token of type "MCP agent"
# minted by an mcp: user. MCP must be switched on for the space by the Core's operator.
# Env: MCP (default http://localhost:3046/minimal/mcp/rpc/v1), TYPE (pg: RisingWave connects as Postgres), DB (acme)
set -uo pipefail
HDR="${1:-headers-mcp.txt}"
MCP="${MCP:-http://localhost:3046/minimal/mcp/rpc/v1}"
SID=()

rpc() { # method params-json -> response body
  curl -sS -m 30 -H @"$HDR" -H 'Content-Type: application/json' ${SID[@]+"${SID[@]}"} \
    -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"$1\",\"params\":$2}" "$MCP"
}
text() { python3 -c 'import json,sys; print(json.load(sys.stdin)["result"]["content"][0]["text"])'; }

read_rows() { # table order-by (RisingWave returns rows in no fixed order without one)
  local args="{\"type\":\"${TYPE:-pg}\",\"schema\":\"${DB:-acme}\",\"table\":\"$1\",\"query\":{\"oy\":\"$2\"},\"page_size\":3,\"page_number\":0}"
  printf '$ tools/call auto_read_rows\n  %s\n' "$args"
  rpc tools/call "{\"name\":\"auto_read_rows\",\"arguments\":$args}" | text
  echo
}

echo "\$ tools/list"
rpc tools/list '{}' | python3 -c 'import json,sys; print(len(json.load(sys.stdin)["result"]["tools"]), "tools")'
echo
sid=$(rpc tools/call '{"name":"start_ai_session","arguments":{"name":"risingwave-quickstart","context":"MCP beat of the RisingWave quickstart"}}' \
  | text | python3 -c 'import json,sys; print(json.load(sys.stdin)["session_id"])') || { echo "no session"; exit 1; }
SID=(-H "X-Session-Id: $sid")
echo "\$ tools/call start_ai_session   -> session started (id sent as X-Session-Id)"
echo
read_rows department id.as
read_rows mv_hours_by_department name.as
read_rows salary id.as
