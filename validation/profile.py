"""Profile Group F sources and measure raw join cardinality."""
import csv
import json
import sqlite3
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

KEYS = {
    "gateway_requests": ["gateway_system", "gateway_reference"],
    "processor_events": ["processor_system", "event_id", "version"],
    "refund_events": ["processor_system", "refund_id", "version"],
    "settlement_lines": ["provider_system", "posting_id", "version"],
    "reference_mappings": ["mapping_system", "mapping_id", "version"],
    "terminal_assignments": ["terminal_system", "assignment_id"],
    "delivery_manifests": ["source_table", "delivery_id"],
    "merchant_campaigns": ["merchant_system", "campaign_id"],
    "terminal_service_tickets": ["terminal_system", "ticket_id"],
}


def load_source(db, directory, source, keys):
    with (directory / f"{source}.csv").open(encoding="utf-8-sig", newline="") as file:
        reader = csv.reader(file, strict=True)
        columns = next(reader)
        if not set(keys) <= set(columns) or len(columns) != len(set(columns)):
            raise ValueError(f"Invalid header for {source}")
        fields = ", ".join('"' + name.replace('"', '""') + '" TEXT' for name in columns)
        db.execute(f"CREATE TABLE {source} ({fields})")
        placeholders = ", ".join("?" for _ in columns)
        db.executemany(f"INSERT INTO {source} VALUES ({placeholders})", reader)
    key_columns = ", ".join(keys)
    db.execute(f"CREATE INDEX {source}_key ON {source} ({key_columns})")
    return columns


def profile(db, source, keys, columns):
    key_columns = ", ".join(keys)
    missing_key = " OR ".join(f"TRIM({key}) = ''" for key in keys)
    rows, missing = db.execute(
        f"SELECT COUNT(*), COUNT(CASE WHEN {missing_key} THEN 1 END) FROM {source}"
    ).fetchone()
    distinct, repeated = db.execute(f"""
        SELECT COUNT(*), COUNT(CASE WHEN occurrences > 1 THEN 1 END)
        FROM (SELECT COUNT(*) AS occurrences FROM {source}
              WHERE NOT ({missing_key}) GROUP BY {key_columns})
    """).fetchone()
    payload = ", ".join(
        '"' + name.replace('"', '""') + '"'
        for name in columns if name in keys or name not in {"source_row_id", "delivery_id"}
    )
    conflicts = db.execute(f"""
        SELECT COUNT(*) FROM (
            SELECT {key_columns}
            FROM (SELECT DISTINCT {payload} FROM {source} WHERE NOT ({missing_key}))
            GROUP BY {key_columns} HAVING COUNT(*) > 1
        )
    """).fetchone()[0]
    result = {
        "key": keys, "rows": rows, "rows_with_blank_key": missing,
        "distinct_complete_keys": distinct, "repeated_complete_keys": repeated,
        "extra_rows_per_complete_key": rows - missing - distinct,
        "conflicting_payload_keys": conflicts,
    }
    if "version" in keys:
        result["invalid_versions"] = db.execute(f"""
            SELECT COUNT(*) FROM {source}
            WHERE version = '' OR version GLOB '*[^0-9]*' OR CAST(version AS INT) < 1
        """).fetchone()[0]
    if source != "delivery_manifests":
        result["rows_without_source_manifest"] = db.execute(f"""
            SELECT COUNT(*) FROM {source} AS s
            WHERE NOT EXISTS (
                SELECT 1 FROM delivery_manifests AS m
                WHERE m.source_table = ? AND m.delivery_id = s.delivery_id
            )
        """, (source,)).fetchone()[0]
    return result


def join_metrics(db):
    for right, left_keys, right_keys in [
        ("reference_mappings", ("gateway_system", "gateway_reference"),
         ("gateway_system", "gateway_reference")),
        ("terminal_service_tickets", ("terminal_system", "terminal_id"),
         ("terminal_system", "terminal_id")),
    ]:
        results = []
        for table, keys, side in [
            ("gateway_requests", left_keys, "left"),
            (right, right_keys, "right"),
        ]:
            first, second = keys
            results.append(f"""
                SELECT '{side}' AS side, {first} AS ns, {second} AS ref, COUNT(*) AS n
                FROM {table} GROUP BY {first}, {second}
            """)
        yield from (
            (right, *row) for row in db.execute(f"""
                WITH counts AS ({' UNION ALL '.join(results)}),
                lhs AS (SELECT * FROM counts WHERE side = 'left'),
                rhs AS (SELECT * FROM counts WHERE side = 'right')
                SELECT 'left_before', COALESCE(SUM(n), 0), COUNT(*) FROM lhs
                UNION ALL
                SELECT 'right_before', COALESCE(SUM(n), 0), COUNT(*) FROM rhs
                UNION ALL
                SELECT 'inner_join', COALESCE(SUM(lhs.n * rhs.n), 0), COUNT(*)
                FROM lhs JOIN rhs USING (ns, ref) WHERE ns <> '' AND ref <> ''
                UNION ALL
                SELECT 'left_join', COALESCE(SUM(lhs.n * COALESCE(rhs.n, 1)), 0), COUNT(*)
                FROM lhs LEFT JOIN rhs ON lhs.ns = rhs.ns AND lhs.ref = rhs.ref
                    AND lhs.ns <> '' AND lhs.ref <> ''
            """)
        )


def main(input_directory, output_directory):
    output_directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp, sqlite3.connect(Path(temp) / "profile.db") as db:
        columns = {
            source: load_source(db, input_directory, source, keys)
            for source, keys in KEYS.items()
        }
        report = {
            source: profile(db, source, keys, columns[source])
            for source, keys in KEYS.items()
        }
        metrics = list(join_metrics(db))
    (output_directory / "validation_report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    with (output_directory / "join_cardinality.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(["right_source", "stage", "rows", "distinct_join_keys"])
        writer.writerows(metrics)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
