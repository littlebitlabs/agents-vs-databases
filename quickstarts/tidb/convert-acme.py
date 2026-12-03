#!/usr/bin/env python3
"""Convert the Acme HR Postgres dataset to TiDB (MySQL-compatible) SQL.

Usage: convert-acme.py <acme-database.sql> <out-dir>

Writes 00-schema.sql (database, 8 tables, indexes) and one insert file per
table. Ids are written explicitly (1..n in source order) so they match the
Postgres SERIAL ids on any TiDB topology. Re-running the output is safe:
the schema file drops and recreates the tables.
"""
import os
import re
import sys
from collections import defaultdict

SCHEMA = """\
CREATE DATABASE IF NOT EXISTS acme DEFAULT CHARACTER SET utf8mb4;
USE acme;

DROP TABLE IF EXISTS attendance, leave_request, hike, salary, audit_note,
    employee, department, holiday;

CREATE TABLE department (
    id          INT PRIMARY KEY,
    name        VARCHAR(60) NOT NULL,
    cost_centre VARCHAR(12) NOT NULL,
    head_email  VARCHAR(120),
    created_at  DATETIME NOT NULL
);

CREATE TABLE employee (
    id            INT PRIMARY KEY,
    full_name     VARCHAR(120) NOT NULL,
    email         VARCHAR(160) NOT NULL,
    department_id INT NOT NULL,
    manager_id    INT,
    title         VARCHAR(80) NOT NULL,
    hired_on      DATE NOT NULL,
    left_on       DATE,
    phone         VARCHAR(32),
    is_active     BOOLEAN NOT NULL,
    KEY idx_employee_department (department_id),
    KEY idx_employee_manager (manager_id)
);

CREATE TABLE salary (
    id           INT PRIMARY KEY,
    employee_id  INT NOT NULL,
    amount       DECIMAL(12,2) NOT NULL,
    currency     VARCHAR(3) NOT NULL,
    effective_on DATE NOT NULL,
    KEY idx_salary_employee (employee_id, effective_on)
);

CREATE TABLE hike (
    id           INT PRIMARY KEY,
    employee_id  INT NOT NULL,
    pct          DECIMAL(12,2) NOT NULL,
    reason       VARCHAR(40) NOT NULL,
    effective_on DATE NOT NULL,
    KEY idx_hike_employee (employee_id, effective_on)
);

CREATE TABLE holiday (
    id       INT PRIMARY KEY,
    name     VARCHAR(60) NOT NULL,
    region   VARCHAR(4) NOT NULL,
    observed DATE NOT NULL,
    KEY idx_holiday_observed (region, observed)
);

CREATE TABLE leave_request (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    kind        VARCHAR(16) NOT NULL,
    status      VARCHAR(10) NOT NULL,
    start_on    DATE NOT NULL,
    end_on      DATE NOT NULL,
    days        INT NOT NULL,
    note        VARCHAR(200),
    KEY idx_leave_employee (employee_id, start_on),
    KEY idx_leave_status (status)
);

CREATE TABLE attendance (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    on_date     DATE NOT NULL,
    hours       DECIMAL(12,2) NOT NULL,
    source      VARCHAR(12) NOT NULL,
    KEY idx_attendance_employee (employee_id, on_date)
);

CREATE TABLE audit_note (
    id          INT PRIMARY KEY,
    employee_id INT NOT NULL,
    author      VARCHAR(120) NOT NULL,
    body        TEXT NOT NULL,
    written_at  DATETIME NOT NULL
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
                assert "\\" not in m.group(3), "backslash needs MySQL escaping"
                rows[m.group(1)].append((m.group(2), m.group(3)))
    return rows


def write_inserts(path: str, table: str, entries: list) -> None:
    cols = entries[0][0]
    assert all(c == cols for c, _ in entries), f"mixed columns in {table}"
    values = [f"({i}, {vals})" for i, (_, vals) in enumerate(entries, 1)]
    with open(path, "w", encoding="utf-8") as out:
        out.write("USE acme;\n")
        for start in range(0, len(values), CHUNK):
            out.write(f"INSERT INTO {table} (id, {cols}) VALUES\n")
            out.write(",\n".join(values[start:start + CHUNK]) + ";\n")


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
