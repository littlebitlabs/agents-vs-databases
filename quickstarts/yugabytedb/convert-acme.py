#!/usr/bin/env python3
"""Convert the Acme HR Postgres dataset to a YugabyteDB (YSQL) load.

Usage: convert-acme.py <acme-database.sql> <out-dir>

The Postgres file loads into YSQL unchanged; this converter only makes the
load fast and the layout deliberate:
  - rows are batched (one INSERT per 5,000 rows, not one round trip per row);
  - the seven small tables are colocated (they share one tablet) and `attendance`, the volume table, is hash-sharded
    on id into 3 tablets;
  - ids are written explicitly (1..n in source order) and each SERIAL sequence
    is then moved past them, so ids match Postgres on any topology.
Writes 00-schema.sql, one insert file per table, and 09-sequences.sql.
Re-running the output is safe: the schema file drops and recreates the tables.
"""
import os
import re
import sys
from collections import defaultdict

SCHEMA = """\
-- Run in a colocated database (load-acme.sh creates it: CREATE DATABASE acme WITH COLOCATION = true).
SET client_min_messages = warning;

DROP TABLE IF EXISTS attendance, leave_request, hike, salary, audit_note,
    employee, department, holiday;

CREATE TABLE department (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(60) NOT NULL,
    cost_centre VARCHAR(12) NOT NULL,
    head_email  VARCHAR(120),
    created_at  TIMESTAMP NOT NULL
);

CREATE TABLE employee (
    id            SERIAL PRIMARY KEY,
    full_name     VARCHAR(120) NOT NULL,
    email         VARCHAR(160) NOT NULL,
    department_id INTEGER NOT NULL,
    manager_id    INTEGER,
    title         VARCHAR(80) NOT NULL,
    hired_on      DATE NOT NULL,
    left_on       DATE,
    phone         VARCHAR(32),
    is_active     BOOLEAN NOT NULL
);

CREATE TABLE salary (
    id           SERIAL PRIMARY KEY,
    employee_id  INTEGER NOT NULL,
    amount       NUMERIC(12,2) NOT NULL,
    currency     VARCHAR(3) NOT NULL,
    effective_on DATE NOT NULL
);

CREATE TABLE hike (
    id           SERIAL PRIMARY KEY,
    employee_id  INTEGER NOT NULL,
    pct          NUMERIC(12,2) NOT NULL,
    reason       VARCHAR(40) NOT NULL,
    effective_on DATE NOT NULL
);

CREATE TABLE holiday (
    id       SERIAL PRIMARY KEY,
    name     VARCHAR(60) NOT NULL,
    region   VARCHAR(4) NOT NULL,
    observed DATE NOT NULL
);

CREATE TABLE leave_request (
    id          SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL,
    kind        VARCHAR(16) NOT NULL,
    status      VARCHAR(10) NOT NULL,
    start_on    DATE NOT NULL,
    end_on      DATE NOT NULL,
    days        INTEGER NOT NULL,
    note        VARCHAR(200)
);

-- The volume table opts out of colocation and is hash-sharded on id.
CREATE TABLE attendance (
    id          SERIAL,
    employee_id INTEGER NOT NULL,
    on_date     DATE NOT NULL,
    hours       NUMERIC(12,2) NOT NULL,
    source      VARCHAR(12) NOT NULL,
    PRIMARY KEY (id HASH)
) WITH (COLOCATION = false) SPLIT INTO 3 TABLETS;

CREATE TABLE audit_note (
    id          SERIAL PRIMARY KEY,
    employee_id INTEGER NOT NULL,
    author      VARCHAR(120) NOT NULL,
    body        TEXT NOT NULL,
    written_at  TIMESTAMP NOT NULL
);

CREATE INDEX idx_employee_department ON employee (department_id);
CREATE INDEX idx_employee_manager    ON employee (manager_id);
CREATE INDEX idx_salary_employee     ON salary (employee_id, effective_on);
CREATE INDEX idx_hike_employee       ON hike (employee_id, effective_on);
CREATE INDEX idx_leave_employee      ON leave_request (employee_id, start_on);
CREATE INDEX idx_leave_status        ON leave_request (status);
CREATE INDEX idx_holiday_observed    ON holiday (region, observed);
-- Range index on its own single tablet: one employee's days sit next to each other.
CREATE INDEX idx_attendance_employee ON attendance (employee_id ASC, on_date ASC);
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


def write_sequences(path: str, tables: list) -> None:
    """Move each SERIAL sequence past the explicit ids."""
    with open(path, "w", encoding="utf-8") as out:
        for t in tables:
            out.write(f"SELECT setval(pg_get_serial_sequence('{t}', 'id'), "
                      f"(SELECT MAX(id) FROM {t})) AS {t}_last_id;\n")


def main(src: str, dst: str) -> None:
    rows = read_rows(src)
    os.makedirs(dst, exist_ok=True)
    with open(f"{dst}/00-schema.sql", "w", encoding="utf-8") as out:
        out.write(SCHEMA)
    for n, (table, entries) in enumerate(rows.items(), 1):
        write_inserts(f"{dst}/{n:02d}-insert-{table}.sql", table, entries)
    write_sequences(f"{dst}/{len(rows) + 1:02d}-sequences.sql", list(rows))
    counts = {t: len(v) for t, v in rows.items()}
    print(f"wrote {len(rows) + 2} files to {dst}/: {sum(counts.values())} rows", counts)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
