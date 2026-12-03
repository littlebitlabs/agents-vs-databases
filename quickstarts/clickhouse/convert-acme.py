#!/usr/bin/env python3
"""Convert the Acme HR dataset (Postgres SQL) to ClickHouse SQL.

Postgres SERIAL ids are implicit in the source inserts; ClickHouse has no
auto-increment, so each row gets an explicit id (1..N in file order — the
dataset is deterministic). Value literals pass through untouched: Postgres
escaping ('') and NULL are valid in ClickHouse VALUES.

ClickHouse's HTTP interface runs one statement per request, so output is a
directory of numbered single-statement files (load-acme.sh sends them in order).

Usage: convert-acme.py <acme-database.sql> <out-dir>
"""
import os
import re
import sys
from collections import defaultdict

DDL = """\
CREATE DATABASE IF NOT EXISTS acme;

CREATE TABLE acme.department (
    id UInt32, name String, cost_centre String,
    head_email Nullable(String), created_at DateTime
) ENGINE = MergeTree ORDER BY id;

CREATE TABLE acme.employee (
    id UInt32, full_name String, email String, department_id UInt32,
    manager_id Nullable(UInt32), title String, hired_on Date,
    left_on Nullable(Date), phone Nullable(String), is_active Bool
) ENGINE = MergeTree ORDER BY id;

CREATE TABLE acme.salary (
    id UInt32, employee_id UInt32, amount Decimal(12,2),
    currency FixedString(3), effective_on Date
) ENGINE = MergeTree ORDER BY id;

CREATE TABLE acme.hike (
    id UInt32, employee_id UInt32, pct Decimal(12,2),
    reason String, effective_on Date
) ENGINE = MergeTree ORDER BY id;

CREATE TABLE acme.holiday (
    id UInt32, name String, region String, observed Date
) ENGINE = MergeTree ORDER BY id;

CREATE TABLE acme.leave_request (
    id UInt32, employee_id UInt32, kind String, status String,
    start_on Date, end_on Date, days UInt16, note Nullable(String)
) ENGINE = MergeTree ORDER BY id;

CREATE TABLE acme.attendance (
    id UInt32, employee_id UInt32, on_date Date,
    hours Decimal(12,2), source String
) ENGINE = MergeTree ORDER BY id;

CREATE TABLE acme.audit_note (
    id UInt32, employee_id UInt32, author String, body String,
    written_at DateTime
) ENGINE = MergeTree ORDER BY id;
"""

INSERT_RE = re.compile(r"^INSERT INTO (\w+) \(([^)]+)\) VALUES \((.*)\);$")


def main(src: str, dst: str) -> None:
    rows = defaultdict(list)   # table -> [(cols, raw_values)]
    with open(src, encoding="utf-8") as f:
        for line in f:
            m = INSERT_RE.match(line.rstrip("\n"))
            if m:
                rows[m.group(1)].append((m.group(2), m.group(3)))

    os.makedirs(dst, exist_ok=True)
    n = 0
    for stmt in DDL.split(";"):
        stmt = stmt.strip()
        if stmt:
            name = "database" if stmt.startswith("CREATE DATABASE") else \
                stmt.split("acme.")[1].split(" ")[0].strip("(\n ")
            with open(f"{dst}/{n:02d}-create-{name}.sql", "w") as out:
                out.write(stmt + "\n")
            n += 1
    for table, entries in rows.items():
        cols = entries[0][0]
        assert all(c == cols for c, _ in entries), f"mixed columns in {table}"
        with open(f"{dst}/{n:02d}-insert-{table}.sql", "w", encoding="utf-8") as out:
            out.write(f"INSERT INTO acme.{table} (id, {cols}) VALUES\n")
            out.write(",\n".join(
                f"({i}, {vals})" for i, (_, vals) in enumerate(entries, 1)
            ))
            out.write("\n")
        n += 1
    counts = {t: len(v) for t, v in rows.items()}
    print(f"wrote {n} files to {dst}/: {sum(counts.values())} rows", counts)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
