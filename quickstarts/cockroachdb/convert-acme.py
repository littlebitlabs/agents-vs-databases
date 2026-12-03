#!/usr/bin/env python3
"""Convert the Acme HR Postgres dataset to a CockroachDB load.

Usage: convert-acme.py <acme-database.sql> <out-dir>

CockroachDB runs the Postgres file without an error, but two things change:
  - SERIAL is not a 1..n sequence here. It is INT8 DEFAULT unique_rowid(), so
    the ids come out as 19-digit numbers and no longer match the foreign-key
    columns (employee.department_id is 1..12). Ids are therefore written
    explicitly (1..n in source order). The columns stay SERIAL, so later
    inserts still get a unique id.
  - 22,444 single-row INSERTs are 22,444 transactions. Rows are batched
    (one INSERT per 1,000 rows).
The table definitions and the 8 indexes are the Postgres ones, unchanged.
Writes 00-schema.sql and one insert file per table.
Re-running the output is safe: the schema file drops and recreates the tables.
"""
import os
import re
import sys
from collections import defaultdict

HEADER = """\
-- Acme HR for CockroachDB: the Postgres table definitions, unchanged.
-- "warning" hides the notice CockroachDB prints for every SERIAL primary key.
SET client_min_messages = warning;

DROP TABLE IF EXISTS attendance, leave_request, hike, salary, audit_note,
    employee, department, holiday;

"""

INSERT_RE = re.compile(r"^INSERT INTO (\w+) \(([^)]+)\) VALUES \((.*)\);$")
CHUNK = 1000  # rows per INSERT statement


def read_source(src: str):
    """Return (CREATE TABLE and CREATE INDEX text, table -> [(columns, values)])."""
    ddl, rows, keep = [], defaultdict(list), False
    with open(src, encoding="utf-8") as f:
        for line in f:
            m = INSERT_RE.match(line.rstrip("\n"))
            if m:
                rows[m.group(1)].append((m.group(2), m.group(3)))
            elif line.startswith(("CREATE TABLE", "CREATE INDEX")):
                keep = True
            if keep and not m:
                ddl.append(line)
                keep = not line.rstrip().endswith(";")
                if not keep and line.startswith(")"):
                    ddl.append("\n")
    return "".join(ddl), rows


def write_inserts(path: str, table: str, entries: list) -> None:
    cols = entries[0][0]
    assert all(c == cols for c, _ in entries), f"mixed columns in {table}"
    values = [f"({i}, {vals})" for i, (_, vals) in enumerate(entries, 1)]
    with open(path, "w", encoding="utf-8") as out:
        for start in range(0, len(values), CHUNK):
            out.write(f"INSERT INTO {table} (id, {cols}) VALUES\n")
            out.write(",\n".join(values[start:start + CHUNK]) + ";\n")


def main(src: str, dst: str) -> None:
    ddl, rows = read_source(src)
    os.makedirs(dst, exist_ok=True)
    with open(f"{dst}/00-schema.sql", "w", encoding="utf-8") as out:
        out.write(HEADER + ddl)
    for n, (table, entries) in enumerate(rows.items(), 1):
        write_inserts(f"{dst}/{n:02d}-insert-{table}.sql", table, entries)
    counts = {t: len(v) for t, v in rows.items()}
    print(f"wrote {len(rows) + 1} files to {dst}/: {sum(counts.values())} rows", counts)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
