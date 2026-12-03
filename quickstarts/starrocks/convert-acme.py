#!/usr/bin/env python3
"""Convert the Acme HR Postgres dataset to StarRocks SQL.

Usage: convert-acme.py <acme-database.sql> <out-dir>

Writes 00-schema.sql (database and 8 tables) and one insert file per table.
What differs from Postgres / MySQL:
- Every table is a StarRocks Primary Key table: PRIMARY KEY (id) comes after
  the column list, the key column is NOT NULL; and DISTRIBUTED BY HASH(id)
  is required. Bucket count is left to StarRocks.
- No secondary KEY/INDEX clauses: StarRocks stores columns and sorts by key.
- VARCHAR(n) counts bytes, not characters, so lengths are 4x the Postgres
  character length (UTF-8 names such as "Bergström" need it). TEXT -> STRING.
- No replication_num here: the cluster default applies (1 on the allin1
  container, 3 on a managed cluster).
Ids are written explicitly (1..n in source order) to match the SERIAL ids.
Re-running the output is safe: the schema file drops and recreates the tables.
"""
import os
import re
import sys
from collections import defaultdict

DB = os.environ.get("SR_DB", "acme_sr")

TABLES = {
    "department": "name VARCHAR(240) NOT NULL; cost_centre VARCHAR(48) NOT NULL;"
                  " head_email VARCHAR(480); created_at DATETIME NOT NULL",
    "employee": "full_name VARCHAR(480) NOT NULL; email VARCHAR(640) NOT NULL;"
                " department_id INT NOT NULL; manager_id INT; title VARCHAR(320) NOT NULL;"
                " hired_on DATE NOT NULL; left_on DATE; phone VARCHAR(128); is_active BOOLEAN NOT NULL",
    "salary": "employee_id INT NOT NULL; amount DECIMAL(12,2) NOT NULL;"
              " currency VARCHAR(12) NOT NULL; effective_on DATE NOT NULL",
    "hike": "employee_id INT NOT NULL; pct DECIMAL(12,2) NOT NULL;"
            " reason VARCHAR(160) NOT NULL; effective_on DATE NOT NULL",
    "holiday": "name VARCHAR(240) NOT NULL; region VARCHAR(16) NOT NULL; observed DATE NOT NULL",
    "leave_request": "employee_id INT NOT NULL; kind VARCHAR(64) NOT NULL; status VARCHAR(40) NOT NULL;"
                     " start_on DATE NOT NULL; end_on DATE NOT NULL; days INT NOT NULL; note VARCHAR(800)",
    "attendance": "employee_id INT NOT NULL; on_date DATE NOT NULL;"
                  " hours DECIMAL(12,2) NOT NULL; source VARCHAR(48) NOT NULL",
    "audit_note": "employee_id INT NOT NULL; author VARCHAR(480) NOT NULL;"
                  " body STRING NOT NULL; written_at DATETIME NOT NULL",
}

INSERT_RE = re.compile(r"^INSERT INTO (\w+) \(([^)]+)\) VALUES \((.*)\);$")
CHUNK = 5000  # rows per INSERT statement


def schema() -> str:
    out = [f"CREATE DATABASE IF NOT EXISTS {DB};", f"USE {DB};",
           "DROP MATERIALIZED VIEW IF EXISTS attendance_monthly;", ""]
    for table, cols in TABLES.items():
        body = ",\n    ".join(["id INT NOT NULL"] + [c.strip() for c in cols.split(";")])
        out.append(f"DROP TABLE IF EXISTS {table} FORCE;")
        out.append(f"CREATE TABLE {table} (\n    {body}\n)\nPRIMARY KEY (id)\nDISTRIBUTED BY HASH(id);\n")
    return "\n".join(out)


def read_rows(src: str) -> dict:
    """table -> [(columns, raw_values)] in source order."""
    rows = defaultdict(list)
    with open(src, encoding="utf-8") as f:
        for line in f:
            m = INSERT_RE.match(line.rstrip("\n"))
            if m:
                assert "\\" not in m.group(3), "backslash needs MySQL escaping"
                rows[m.group(1)].append((m.group(2), m.group(3)))
    return rows


def write_inserts(path: str, table: str, entries: list) -> None:
    cols = entries[0][0]
    assert all(c == cols for c, _ in entries), f"mixed columns in {table}"
    values = [f"({i}, {vals})" for i, (_, vals) in enumerate(entries, 1)]
    with open(path, "w", encoding="utf-8") as out:
        out.write(f"USE {DB};\n")
        for start in range(0, len(values), CHUNK):
            out.write(f"INSERT INTO {table} (id, {cols}) VALUES\n")
            out.write(",\n".join(values[start:start + CHUNK]) + ";\n")


def main(src: str, dst: str) -> None:
    rows = read_rows(src)
    assert set(rows) == set(TABLES), f"tables differ: {sorted(rows)}"
    os.makedirs(dst, exist_ok=True)
    with open(f"{dst}/00-schema.sql", "w", encoding="utf-8") as out:
        out.write(schema())
    for n, (table, entries) in enumerate(rows.items(), 1):
        write_inserts(f"{dst}/{n:02d}-insert-{table}.sql", table, entries)
    counts = {t: len(v) for t, v in rows.items()}
    print(f"wrote {len(rows) + 1} files to {dst}/: {sum(counts.values())} rows", counts)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
