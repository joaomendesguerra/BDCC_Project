"""Measure source-reference linkage through eligible mappings at C1 and C2."""

import sys

import duckdb

CUTOFFS = {"C1": "2026-02-01T08:00:00Z", "C2": "2026-02-02T08:00:00Z"}
FACTS = {
    "processor_events": ("processor_system", "event_id", "processor_reference"),
    "refund_events": ("processor_system", "refund_id", "processor_reference"),
    "settlement_lines": ("provider_system", "posting_id", "provider_reference"),
}


def eligible(source, effective_column):
    return f"""
        SELECT s.*
        FROM read_csv('/input/{source}.csv', all_varchar=true) s
        WHERE EXISTS (
            SELECT 1 FROM manifest m
            WHERE m.source_table = '{source}' AND m.delivery_id = s.delivery_id
              AND try_cast(m.delivered_at AS TIMESTAMPTZ) <= $cutoff::TIMESTAMPTZ
        )
        AND try_cast(s.{effective_column} AS TIMESTAMPTZ) <= $cutoff::TIMESTAMPTZ
    """


def latest(source, system, fact_id):
    return f"""
        SELECT *
        FROM ({eligible(source, 'effective_at')})
        WHERE regexp_full_match(version, '[0-9]+') AND try_cast(version AS BIGINT) > 0
        QUALIFY dense_rank() OVER (
            PARTITION BY {system}, {fact_id} ORDER BY version::BIGINT DESC
        ) = 1
    """


def measure(db, name, cutoff, writer):
    db.execute(f"""
        CREATE OR REPLACE TEMP TABLE gateways AS
        SELECT DISTINCT gateway_system, gateway_reference
        FROM ({eligible('gateway_requests', 'request_timestamp')})
    """, {"cutoff": cutoff})
    db.execute(f"""
        CREATE OR REPLACE TEMP TABLE mapping_coverage AS
        WITH candidates AS (
            SELECT DISTINCT mapping_system, mapping_id, from_system, from_reference,
                            gateway_system, gateway_reference, effective_at
            FROM ({latest('reference_mappings', 'mapping_system', 'mapping_id')})
        ), checked AS (
            SELECT *, count(*) OVER (PARTITION BY mapping_system, mapping_id) > 1 AS conflict
            FROM candidates
        )
        SELECT from_system, from_reference,
               count(DISTINCT (m.gateway_system, m.gateway_reference)) FILTER (
                   WHERE nullif(trim(m.gateway_system), '') IS NOT NULL
                     AND nullif(trim(m.gateway_reference), '') IS NOT NULL
               ) AS targets,
               count(g.gateway_reference) AS available_targets,
               bool_or(m.conflict) AS mapping_conflict
        FROM checked m LEFT JOIN gateways g USING (gateway_system, gateway_reference)
        GROUP BY from_system, from_reference
    """, {"cutoff": cutoff})
    for source, (system, fact_id, reference) in FACTS.items():
        counts = db.execute(f"""
            WITH refs AS (
                SELECT DISTINCT {system} AS from_system, {reference} AS from_reference
                FROM ({latest(source, system, fact_id)})
            ), classified AS (
                SELECT CASE
                    WHEN nullif(trim(from_system), '') IS NULL
                      OR nullif(trim(from_reference), '') IS NULL THEN 'blank_reference'
                    WHEN targets > 1 THEN 'ambiguous'
                    WHEN mapping_conflict THEN 'mapping_conflict'
                    WHEN coalesce(targets, 0) = 0 THEN 'no_mapping'
                    WHEN available_targets = 0 THEN 'gateway_unavailable'
                    ELSE 'linked'
                END AS status
                FROM refs LEFT JOIN mapping_coverage USING (from_system, from_reference)
            )
            SELECT count(*),
                   count_if(status = 'linked'), count_if(status = 'no_mapping'),
                   count_if(status = 'gateway_unavailable'), count_if(status = 'ambiguous'),
                   count_if(status = 'mapping_conflict'), count_if(status = 'blank_reference')
            FROM classified
        """, {"cutoff": cutoff}).fetchone()
        counts = tuple(value or 0 for value in counts)
        if counts[0] != sum(counts[1:]):
            raise RuntimeError(f"Inconsistent linkage counts for {name}, {source}")
        writer.writerow([name, cutoff, source, *counts])


def main(output):
    import csv

    with duckdb.connect(config={"memory_limit": "2GB", "threads": "2"}) as db:
        db.execute("""
            CREATE TEMP TABLE manifest AS
            SELECT * FROM read_csv('/input/delivery_manifests.csv', all_varchar=true)
        """)
        with open(output, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow([
                "cutoff", "cutoff_utc", "source", "distinct_references", "linked",
                "no_mapping", "gateway_unavailable", "ambiguous", "mapping_conflict",
                "blank_reference",
            ])
            for name, cutoff in CUTOFFS.items():
                measure(db, name, cutoff, writer)


if __name__ == "__main__":
    main(sys.argv[1])
