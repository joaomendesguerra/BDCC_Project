"""Reconcile delivery declarations and export one traceable capture conflict."""

from pathlib import Path

import duckdb

from cutoff_linkage import CUTOFFS, eligible

SOURCES = (
    "gateway_requests", "processor_events", "refund_events", "settlement_lines",
    "reference_mappings", "terminal_assignments", "merchant_campaigns",
    "terminal_service_tickets",
)


def delivery_counts(db, output):
    for source in SOURCES:
        db.execute(f"""
            INSERT INTO observed
            SELECT '{source}', delivery_id, count(*)
            FROM read_csv('/input/{source}.csv', all_varchar=true)
            GROUP BY delivery_id
        """)
    db.execute(f"""
        COPY (
            WITH declared AS (
                SELECT source_table, delivery_id, count(*) AS declarations,
                       min(try_cast(declared_row_count AS BIGINT)) FILTER (
                           WHERE regexp_full_match(declared_row_count, '[0-9]+')
                       ) AS declared_rows
                FROM manifest
                GROUP BY source_table, delivery_id
            )
            SELECT source_table, delivery_id, coalesce(declarations, 0) AS declarations,
                   declared_rows, coalesce(observed_rows, 0) AS observed_rows,
                   CASE
                     WHEN declarations IS NULL THEN 'MISSING_DECLARATION'
                     WHEN declarations > 1 THEN 'DUPLICATE_DECLARATION'
                     WHEN declared_rows IS NULL THEN 'INVALID_DECLARED_COUNT'
                     WHEN declared_rows <> coalesce(observed_rows, 0) THEN 'COUNT_MISMATCH'
                     ELSE 'MATCH'
                   END AS status
            FROM declared FULL JOIN observed USING (source_table, delivery_id)
            ORDER BY source_table, delivery_id
        ) TO '{output / "delivery_counts.csv"}' (HEADER, DELIMITER ',')
    """)


def capture_conflict(db, output):
    db.execute(f"""
        CREATE TEMP TABLE capture_conflict AS
        WITH possible_conflicts AS (
            SELECT processor_system, event_id
            FROM read_csv('/input/processor_events.csv', all_varchar=true)
            WHERE event_type = 'CAPTURE' AND effective_at LIKE '2026-01-31%'
            GROUP BY processor_system, event_id, version
            HAVING count(DISTINCT amount_minor) > 1
        ), current_events AS (
            SELECT e.*
            FROM ({eligible('processor_events', 'effective_at')}) e
            SEMI JOIN possible_conflicts USING (processor_system, event_id)
            WHERE regexp_full_match(version, '[0-9]+') AND try_cast(version AS BIGINT) > 0
            QUALIFY dense_rank() OVER (
                PARTITION BY processor_system, event_id ORDER BY version::BIGINT DESC
            ) = 1
        ), conflict_key AS (
            SELECT processor_system, event_id
            FROM current_events
            GROUP BY processor_system, event_id
            HAVING count(DISTINCT amount_minor) > 1
               AND count(DISTINCT (
                   processor_reference, event_type, effective_at, currency_cd,
                   settlement_due_at, related_event_id
               )) = 1
               AND bool_and(event_type = 'CAPTURE' AND effective_at LIKE '2026-01-31%')
            ORDER BY processor_system, event_id
            LIMIT 1
        )
        SELECT e.processor_system, e.event_id, e.version, e.processor_reference,
               e.event_type, e.effective_at, e.currency_cd, e.amount_minor,
               e.settlement_due_at, e.related_event_id, e.source_row_id, e.delivery_id,
               m.delivered_at
        FROM current_events e
        JOIN conflict_key USING (processor_system, event_id)
        JOIN manifest m ON m.source_table = 'processor_events' AND m.delivery_id = e.delivery_id
        WHERE try_cast(m.delivered_at AS TIMESTAMPTZ) <= $cutoff::TIMESTAMPTZ
    """, {"cutoff": CUTOFFS["C2"]})
    db.execute(f"""
        COPY (
            SELECT * FROM capture_conflict ORDER BY delivered_at, source_row_id
        ) TO '{output / "capture_conflict.csv"}' (HEADER, DELIMITER ',')
    """)


def main():
    output = Path("/output")
    with duckdb.connect(config={"memory_limit": "2GB", "threads": "2"}) as db:
        db.execute("""
            CREATE TEMP TABLE manifest AS
            SELECT * FROM read_csv('/input/delivery_manifests.csv', all_varchar=true)
        """)
        db.execute("""
            CREATE TEMP TABLE observed (source_table VARCHAR, delivery_id VARCHAR, observed_rows BIGINT)
        """)
        delivery_counts(db, output)
        capture_conflict(db, output)


if __name__ == "__main__":
    main()
