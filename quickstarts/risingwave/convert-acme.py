#!/usr/bin/env python3
"""Convert the Acme HR Postgres dataset to RisingWave SQL.

Usage: convert-acme.py <acme-database.sql> <out-dir>

Writes 00-schema.sql (8 tables) and one insert file per table.
RisingWave speaks the Postgres protocol, but four things in the source differ:
  - SERIAL is not supported: ids are written explicitly (1..n in source order).
  - VARCHAR(n) and NUMERIC(p,s) are not supported: plain VARCHAR and NUMERIC.
  - Secondary indexes are left out: in RisingWave an index is a materialized
    view of its own, and 22,444 rows do not need one.
  - Writes are visible after a flush: every insert file ends with FLUSH.
Re-running the output is safe: the schema file drops and recreates the tables.
"""
import os
import re
import sys
from collections import defaultdict

SCHEMA = """\
DROP MATERIALIZED VIEW IF EXISTS mv_hours_by_department;
DROP TABLE IF EXISTS attendance;
DROP TABLE IF EXISTS leave_request;
DROP TABLE IF EXISTS hike;
DROP TABLE IF EXISTS salary;
DROP TABLE IF EXISTS audit_note;
DROP TABLE IF EXISTS employee;
DROP TABLE IF EXISTS department;
DROP TABLE IF EXISTS holiday;

CREATE TABLE department (
    id          INT PRIMARY KEY,
    name        VARCHAR NOT NULL,
    cost_centre VARCHAR NOT NULL,
    head_email  VARCHAR,
    created_at  TIMESTAMP NOT NULL
);

CREATE TABLE employee (
    id            INT PRIMARY KEY,
    full_name     VARCHAR NOT NULL,
    email         VARCHAR NOT NULL,
    department_id INT NOT NULL,
    manager_id    INT,
    title         VARCHAR NOT NULL,
    hired_on      DATE NOT NULL,
    left_on       DATE,
    phone         VARCHAR,
    is_active     BOOLEAN NOT NULL
);

CREATE TABLE salary (
    id           INT PRIMARY KEY,
    employee_id  INT NOT NULL,
    amount       NUMERIC NOT NULL,
    currency     VARCHAR NOT NULL,
    effective_on DATE NOT NULL
);

CREATE TABLE hike (
    id           INT PRIMARY KEY,
    employee_id  INT NOT NULL,
    pct          NUMERIC NOT NULL,
    reason       VARCHAR NOT NULL,
    effective_on DATE NOT NULL
);

CREATE TABLE holiday (
    id       INT PRIMARY KEY,
    name     VARCHAR NOT NULL,
    region   VARCHAR NOT NULL,
    observed DATE NOT NULL
);

CREATE TABLE leave_request (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    kind        VARCHAR NOT NULL,
    status      VARCHAR NOT NULL,
    start_on    DATE NOT NULL,
    end_on      DATE NOT NULL,
    days        INT NOT NULL,
    note        VARCHAR
);

CREATE TABLE attendance (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    on_date     DATE NOT NULL,
    hours       NUMERIC NOT NULL,
    source      VARCHAR NOT NULL
);

CREATE TABLE audit_note (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    author      VARCHAR NOT NULL,
    body        VARCHAR NOT NULL,
    written_at  TIMESTAMP NOT NULL
);
"""

INSERT_RE = re.compile(r"^INSERT INTO (\w+) \(([^)]+)\) VALUES \((.*)\);$")
CHUNK = 5000  # rows per INSERT statement


def read_rows(src: str) -> dict:
    """table -> [(columns, raw_values)] in source order."""
    rows = defaultdict(list)
    with open(src, encoding="utf-8") as f:
        for line in f:
            m = INSERT_RE.match(line.rstrip("\n"))
            if m:
                rows[m.group(1)].append((m.group(2), m.group(3)))
    return rows


def write_inserts(path: str, table: str, entries: list) -> None:
    cols = entries[0][0]
    assert all(c == cols for c, _ in entries), f"mixed columns in {table}"
    values = [f"({i}, {vals})" for i, (_, vals) in enumerate(entries, 1)]
    with open(path, "w", encoding="utf-8") as out:
        for start in range(0, len(values), CHUNK):
            out.write(f"INSERT INTO {table} (id, {cols}) VALUES\n")
            out.write(",\n".join(values[start:start + CHUNK]) + ";\n")
        out.write("FLUSH;\n")


def main(src: str, dst: str) -> None:
    rows = read_rows(src)
    os.makedirs(dst, exist_ok=True)
    with open(f"{dst}/00-schema.sql", "w", encoding="utf-8") as out:
        out.write(SCHEMA)
    for n, (table, entries) in enumerate(rows.items(), 1):
        write_inserts(f"{dst}/{n:02d}-insert-{table}.sql", table, entries)
    counts = {t: len(v) for t, v in rows.items()}
    print(f"wrote {len(rows) + 1} files to {dst}/: {sum(counts.values())} rows", counts)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
