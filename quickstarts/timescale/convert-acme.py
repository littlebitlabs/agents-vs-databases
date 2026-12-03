#!/usr/bin/env python3
"""Batch the Acme HR Postgres dataset for a remote TimescaleDB.

Usage: convert-acme.py <acme-database.sql> <out-file>

The dataset is plain Postgres SQL and TimescaleDB is Postgres, so nothing is
translated. The source has one INSERT per row (22,444 of them); over a network
that is 22,444 round trips. This joins neighbouring rows of the same table into
multi-row INSERTs of up to 1,000 rows. Every other line is copied unchanged.
"""
import sys

BATCH = 1000
SPLIT = " VALUES "


def flush(out, head, rows):
    for i in range(0, len(rows), BATCH):
        out.write(head + SPLIT + "\n" + ",\n".join(rows[i:i + BATCH]) + ";\n")


def convert(src, out):
    head, rows = None, []
    for line in src:
        if line.startswith("INSERT INTO ") and line.rstrip().endswith(");"):
            h, row = line.rstrip()[:-1].split(SPLIT, 1)
            if h != head:
                flush(out, head, rows)
                head, rows = h, []
            rows.append(row)
            continue
        flush(out, head, rows)
        head, rows = None, []
        out.write(line)
    flush(out, head, rows)


if __name__ == "__main__":
    with open(sys.argv[1], encoding="utf-8") as src, open(sys.argv[2], "w", encoding="utf-8") as out:
        convert(src, out)
