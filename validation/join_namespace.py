"""Count scoped and reference-only raw settlement joins without expanding rows."""

import argparse
import csv
from pathlib import Path

import duckdb

from paths import sql_path


def measure(db, directory):
    def source(name):
        return f"read_csv({sql_path(directory / (name + '.csv'))}, all_varchar=true)"

    db.execute(f"""
        CREATE TEMP TABLE postings AS
        SELECT provider_system, provider_reference, count(*) AS rows
        FROM {source('settlement_lines')}
        GROUP BY provider_system, provider_reference
    """)
    db.execute(f"""
        CREATE TEMP TABLE mappings AS
        SELECT from_system, from_reference, gateway_system, gateway_reference, count(*) AS rows
        FROM {source('reference_mappings')}
        GROUP BY ALL
    """)
    yield ("settlement_input", *db.execute(f"""
        SELECT count(*), count(DISTINCT (provider_system, posting_id)), NULL, NULL
        FROM {source('settlement_lines')}
    """).fetchone())
    yield ("mapping_input", *db.execute("""
        SELECT coalesce(sum(rows), 0), NULL,
               count(DISTINCT (gateway_system, gateway_reference)), NULL
        FROM mappings
    """).fetchone())
    scoped_rows = None
    for label, match in (
        ("scoped", "p.provider_system = m.from_system AND p.provider_reference = m.from_reference"),
        ("reference_only", "p.provider_reference = m.from_reference"),
    ):
        rows, matched_keys, gateway_keys = db.execute(f"""
            WITH matches AS (
                SELECT p.provider_system, p.provider_reference,
                       m.gateway_system, m.gateway_reference, p.rows * m.rows AS pairs
                FROM postings p JOIN mappings m ON {match}
                WHERE nullif(trim(p.provider_reference), '') IS NOT NULL
            ), matching_posting_keys AS (
                SELECT count(DISTINCT (s.provider_system, s.posting_id)) AS keys
                FROM {source('settlement_lines')} s
                SEMI JOIN (SELECT DISTINCT provider_system, provider_reference FROM matches) p
                    USING (provider_system, provider_reference)
            )
            SELECT coalesce(sum(pairs), 0), (SELECT keys FROM matching_posting_keys),
                   count(DISTINCT (gateway_system, gateway_reference))
            FROM matches
        """).fetchone()
        if label == "scoped":
            scoped_rows = rows
        yield (label, rows, matched_keys, gateway_keys, rows - scoped_rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(config={"memory_limit": "2GB", "threads": "2",
                               "preserve_insertion_order": "false"}) as db:
        results = list(measure(db, args.input))
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("stage", "rows", "distinct_posting_keys", "distinct_gateway_keys",
                         "cross_namespace_pairs"))
        writer.writerows(results)


if __name__ == "__main__":
    main()
