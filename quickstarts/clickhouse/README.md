# ClickHouse + Minimal quickstart

Load a small HR dataset into ClickHouse, then serve the tables as governed REST and MCP APIs with [Minimal](https://littlebitlabs.com). Real output is in `transcripts/`, captured on ClickHouse Cloud.

## What you need

- A ClickHouse endpoint (ClickHouse Cloud or self-hosted).
- `curl`.
- A running Minimal Core with Studio.

## Steps

1. Load the data into an empty server (running it twice duplicates the rows):

   ```bash
   export CLICKHOUSE_HOST=<host> CLICKHOUSE_USER=default CLICKHOUSE_PASSWORD='...'   # self-hosted over HTTP: CLICKHOUSE_PORT=8123
   ./load-acme.sh
   ```

2. In Studio, add the database (`acme`), index the tables, and assign a read-only permission template.
3. Save a read-only token as one line in `headers.txt`: `LB-Access-Token: <token>` (`chmod 600`).
4. `./smoke.sh open`, then lock read on `salary` and run `./smoke.sh locked`.

## Files

| File | Purpose |
| --- | --- |
| `convert-acme.py` | Postgres dataset to ClickHouse SQL in `sql/` |
| `load-acme.sh` | loads `sql/` over HTTP(S) |
| `smoke.sh` | replays the REST calls |
| `transcripts/` | captured output: connect, load, hero query, 200, 403, MCP, unlock, audit log |
