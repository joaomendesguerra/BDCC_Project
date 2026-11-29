"""Profile source rules across the release and at payment-day cutoffs."""

import argparse
import csv
from datetime import date, datetime, timezone

import duckdb

from paths import OUTPUT, csv_relation

# Optional fields may be blank, but a supplied value still has to parse.
TIMESTAMPS = {
    "delivery_manifests": ("delivered_at",),
    "gateway_requests": ("request_timestamp",),
    "processor_events": ("effective_at", "settlement_due_at"),
    "refund_events": ("effective_at",),
    "settlement_lines": ("effective_at",),
    "reference_mappings": ("effective_at",),
    "terminal_assignments": ("valid_from", "valid_to"),
    "terminal_service_tickets": ("opened_at", "closed_at"),
    "merchant_campaigns": (),
}
OPTIONAL = {"closed_at", "valid_to", "settlement_due_at"}
DATES = {
    "settlement_lines": ("booking_date",),
    "merchant_campaigns": ("campaign_start", "campaign_end"),
}
AMOUNTS = {
    "gateway_requests": "requested_amount_minor",
    "processor_events": "amount_minor",
    "refund_events": "amount_minor",
    "settlement_lines": "signed_amount_minor",
}
VERSION_KEYS = {
    "processor_events": ("processor_system", "event_id"),
    "refund_events": ("processor_system", "refund_id"),
    "settlement_lines": ("provider_system", "posting_id"),
    "reference_mappings": ("mapping_system", "mapping_id"),
}
REFERENCES = {
    "processor_events": ("processor_system", "processor_reference"),
    "refund_events": ("processor_system", "processor_reference"),
    "settlement_lines": ("provider_system", "provider_reference"),
}


def source_csv(source):
    return csv_relation(source)


def integer(column, signed=False):
    pattern = "[+-]?[0-9]+" if signed else "[0-9]+"
    return f"coalesce(regexp_full_match({column}, '{pattern}') AND try_cast({column} AS BIGINT) IS NOT NULL, false)"


def utc(column):
    return f"""CASE WHEN regexp_full_match(
        {column}, '[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}T[0-9]{{2}}:[0-9]{{2}}:[0-9]{{2}}(\\.[0-9]+)?(Z|\\+00:00)'
    ) THEN try_cast({column} AS TIMESTAMPTZ) END"""


def dated(column):
    return f"CASE WHEN regexp_full_match({column}, '[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}') THEN try_cast({column} AS DATE) END"


def blank(column):
    return f"nullif(trim({column}), '') IS NULL"


def valid_version():
    return f"({integer('version')} AND try_cast(version AS BIGINT) > 0)"


def delivered(source, effective, cutoff=True):
    effective_filter = f"AND {utc('s.' + effective)} <= $cutoff::TIMESTAMPTZ" if cutoff else ""
    limit = "AND m.delivery_time <= $cutoff::TIMESTAMPTZ" if cutoff else ""
    return f"""
        SELECT s.*, m.delivery_time
        FROM {source_csv(source)} s
        LEFT JOIN manifest m ON m.source_table = '{source}' AND m.delivery_id = s.delivery_id
        WHERE true {limit} {effective_filter}
    """


def latest(source):
    system, key = VERSION_KEYS[source]
    return f"""
        SELECT * FROM ({delivered(source, 'effective_at')})
        WHERE {valid_version()}
        QUALIFY dense_rank() OVER (
            PARTITION BY {system}, {key} ORDER BY try_cast(version AS BIGINT) DESC
        ) = 1
    """


def metrics(db, writer, scope, source, table, extra=None):
    checks = {}
    for column in TIMESTAMPS[source]:
        supplied = f" AND NOT ({blank(column)})" if column in OPTIONAL else ""
        checks[f"invalid_utc_{column}"] = f"{utc(column)} IS NULL{supplied}"
    for column in DATES.get(source, ()):
        checks[f"invalid_date_{column}"] = f"{dated(column)} IS NULL"
    if source in AMOUNTS:
        column = AMOUNTS[source]
        signed = source == "settlement_lines"
        amount_is_integer = integer(column, signed=True)
        checks["invalid_integer_amount"] = f"NOT ({amount_is_integer})"
        if not signed:
            checks["nonpositive_integer_amount"] = f"{amount_is_integer} AND try_cast({column} AS BIGINT) <= 0"
        checks["invalid_currency"] = "NOT coalesce(currency_cd IN ('EUR', 'GBP'), false)"
    if source in VERSION_KEYS:
        checks["invalid_positive_version"] = f"NOT coalesce({valid_version()}, false)"
    if source == "settlement_lines":
        checks["blank_bank_id"] = blank("bank_id")
    checks.update(extra or {})
    expressions = ", ".join(f"count(*) FILTER (WHERE {condition})" for condition in checks.values())
    counts = db.execute(f"SELECT count(*){', ' + expressions if expressions else ''} FROM {table} AS r").fetchone()
    for rule, count in zip(("rows_checked", *checks), counts):
        writer.writerow([scope, source, rule, count])


NOT_RECORDED = "event_type = 'CAPTURE' AND amount_minor = 'not_recorded'"
FUTURE = f"{utc('effective_at')} > delivery_time"


def orphan(source):
    column = "related_event_id" if source == "processor_events" else "capture_event_id"
    return f"""
        NOT EXISTS (
            SELECT 1 FROM captures c
            WHERE c.processor_system = r.processor_system AND c.event_id = r.{column}
        )
    """


def capture_issues(db, writer, scope, amount_rows, date_rows):
    counts = db.execute(f"""
        WITH issues AS (
            SELECT processor_system, event_id, true AS bad_amount, false AS bad_date
            FROM {amount_rows} WHERE {NOT_RECORDED}
            UNION ALL
            SELECT processor_system, event_id, false, true FROM {date_rows}
        ), events AS (
            SELECT processor_system, event_id, bool_or(bad_amount) AS bad_amount,
                   bool_or(bad_date) AS bad_date
            FROM issues GROUP BY processor_system, event_id
        )
        SELECT (SELECT count(*) FROM {date_rows}), count(*) FILTER (WHERE bad_date),
               count(*) FILTER (WHERE bad_amount AND bad_date), count(*)
        FROM events
    """).fetchone()
    rules = ("invalid_effective_timestamp_capture_rows", "invalid_effective_timestamp_capture_events",
             "capture_events_with_both_issues", "capture_events_with_either_issue")
    for rule, count in zip(rules, counts):
        writer.writerow([scope, "processor_events", rule, count])


def processor_details(db, writer, scope, table, history=None):
    rows = db.execute(f"""
        SELECT count(DISTINCT (processor_system, event_id)) FILTER (WHERE {NOT_RECORDED})
        FROM {table}
    """).fetchone()
    writer.writerow([scope, "processor_events", "not_recorded_capture_events", rows[0]])
    if history:
        count = db.execute(f"""
            SELECT count(DISTINCT (r.processor_system, r.event_id))
            FROM {table} r
            WHERE {NOT_RECORDED} AND {valid_version()} AND EXISTS (
                SELECT 1 FROM {history} h
                WHERE h.processor_system = r.processor_system AND h.event_id = r.event_id
                  AND regexp_full_match(h.version, '[0-9]+')
                  AND try_cast(h.version AS BIGINT) > try_cast(r.version AS BIGINT)
            )
        """).fetchone()[0]
        writer.writerow([scope, "processor_events", "not_recorded_events_with_higher_version", count])
    counts = db.execute(f"""
        WITH conflicts AS (
            SELECT bool_and(event_type = 'CAPTURE') AS capture_only,
                   count(DISTINCT (
                       processor_reference, event_type, effective_at, currency_cd,
                       settlement_due_at, related_event_id
                   )) = 1 AS amount_only,
                   bool_and({integer('amount_minor')})
                       AND max(try_cast(amount_minor AS HUGEINT)) - min(try_cast(amount_minor AS HUGEINT)) = 75
                       AND count(DISTINCT amount_minor) = 2 AS delta_75
            FROM {table}
            WHERE {valid_version()}
            GROUP BY processor_system, event_id, try_cast(version AS BIGINT)
            HAVING count(DISTINCT (
                processor_reference, event_type, effective_at, currency_cd,
                settlement_due_at, related_event_id, amount_minor
            )) > 1
        )
        SELECT count(*), count(*) FILTER (WHERE capture_only),
               count(*) FILTER (WHERE capture_only AND amount_only AND delta_75)
        FROM conflicts
    """).fetchone()
    for rule, count in zip(("conflict_keys", "capture_only_conflict_keys", "capture_amount_only_delta_75_keys"), counts):
        writer.writerow([scope, "processor_events", rule, count])


def full_release(db, writer):
    db.execute(f"""
        CREATE TEMP TABLE captures AS
        SELECT DISTINCT processor_system, event_id FROM {source_csv('processor_events')}
        WHERE event_type = 'CAPTURE'
    """)
    for source in TIMESTAMPS:
        table = source_csv(source)
        extra = {}
        if source == "processor_events":
            table = f"({delivered(source, 'effective_at', cutoff=False)})"
            extra = {
                "not_recorded_capture_rows": NOT_RECORDED,
                "valid_effective_after_delivery_rows": FUTURE,
                "orphan_reversal_rows": f"event_type = 'REVERSAL' AND ({orphan(source)})",
            }
        elif source == "refund_events":
            extra = {"orphan_refund_rows": orphan(source)}
        metrics(db, writer, "full_release", source, table, extra)
    processor_details(
        db, writer, "full_release", f"({delivered('processor_events', 'effective_at', cutoff=False)})",
        source_csv("processor_events"),
    )
    processor = source_csv("processor_events")
    bad_dates = f"(SELECT * FROM {processor} WHERE event_type = 'CAPTURE' AND {utc('effective_at')} IS NULL)"
    capture_issues(db, writer, "full_release", processor, bad_dates)
    db.execute("DROP TABLE captures")


def payload_columns(db, source):
    fields = db.execute(f"DESCRIBE SELECT * FROM {source_csv(source)}").fetchall()
    return [field[0] for field in fields if field[0] not in {"source_row_id", "delivery_id"}]


def snapshot(db, writer, scope, day, cutoff):
    params = {"cutoff": cutoff}
    db.execute(f"""
        CREATE TEMP TABLE gateway AS
        SELECT gateway_system, gateway_reference,
               min(({utc('request_timestamp')})::DATE) AS payment_day,
               count(DISTINCT ({utc('request_timestamp')})::DATE) AS days
        FROM ({delivered('gateway_requests', 'request_timestamp')})
        GROUP BY gateway_system, gateway_reference
    """, params)
    db.execute(f"""
        CREATE TEMP TABLE mapping AS
        WITH payloads AS (
            SELECT DISTINCT mapping_system, mapping_id, from_system, from_reference,
                            gateway_system, gateway_reference, effective_at
            FROM ({latest('reference_mappings')})
        ), checked AS (
            SELECT *, count(*) OVER (PARTITION BY mapping_system, mapping_id) > 1 AS conflict
            FROM payloads
        )
        SELECT from_system, from_reference,
               CASE WHEN count(DISTINCT (m.gateway_system, m.gateway_reference)) = 1
                         AND NOT bool_or(conflict) AND max(g.days) = 1
                    THEN min(g.payment_day) END AS payment_day
        FROM checked m LEFT JOIN gateway g USING (gateway_system, gateway_reference)
        GROUP BY from_system, from_reference
    """, params)
    db.execute(f"""
        CREATE TEMP TABLE captures AS
        SELECT DISTINCT processor_system, event_id
        FROM ({latest('processor_events')}) WHERE event_type = 'CAPTURE'
    """, params)
    db.execute(f"""
        CREATE TEMP TABLE day_gateway AS
        SELECT DISTINCT * EXCLUDE (source_row_id, delivery_id, delivery_time)
        FROM ({delivered('gateway_requests', 'request_timestamp')})
        WHERE ({utc('request_timestamp')})::DATE = $day::DATE
    """, {**params, "day": day})
    metrics(db, writer, scope, "gateway_requests", "day_gateway")
    db.execute(f"""
        CREATE TEMP TABLE day_assignments AS
        SELECT DISTINCT s.* EXCLUDE (source_row_id, delivery_id, delivery_time)
        FROM ({delivered('terminal_assignments', 'valid_from')}) s
        WHERE EXISTS (
            SELECT 1 FROM day_gateway g
            WHERE g.terminal_system = s.terminal_system AND g.terminal_id = s.terminal_id
              AND {utc('g.request_timestamp')} >= {utc('s.valid_from')}
              AND (({blank('s.valid_to')}) OR {utc('g.request_timestamp')} < {utc('s.valid_to')})
        )
    """, params)
    metrics(db, writer, scope, "terminal_assignments", "day_assignments")
    db.execute(f"""
        CREATE TEMP TABLE day_mappings AS
        SELECT DISTINCT m.* EXCLUDE (source_row_id, delivery_id, delivery_time)
        FROM ({latest('reference_mappings')}) m
        JOIN gateway g USING (gateway_system, gateway_reference)
        WHERE g.days = 1 AND g.payment_day = $day::DATE
    """, {**params, "day": day})
    metrics(db, writer, scope, "reference_mappings", "day_mappings")
    for source, (system, reference) in REFERENCES.items():
        payment_day = "m.payment_day"
        if source == "settlement_lines":
            payment_day = f"coalesce(m.payment_day, {dated('s.booking_date')})"
        pre_eligibility = db.execute(f"""
            SELECT count(*) FILTER (WHERE {utc('s.effective_at')} IS NULL),
                   count(*) FILTER (
                       WHERE {utc('s.effective_at')} <= $cutoff::TIMESTAMPTZ
                         AND NOT coalesce({valid_version()}, false)
                   )
            FROM ({delivered(source, 'effective_at', cutoff=False)}) s
            LEFT JOIN mapping m ON m.from_system = s.{system} AND m.from_reference = s.{reference}
            WHERE s.delivery_time <= $cutoff::TIMESTAMPTZ
              AND ({utc('s.effective_at')} IS NULL OR NOT coalesce({valid_version()}, false))
              AND {payment_day} = $day::DATE
        """, {**params, "day": day}).fetchone()
        for rule, count in zip(("delivered_invalid_effective_timestamp_rows", "eligible_time_invalid_version_rows"), pre_eligibility):
            writer.writerow([scope, source, rule, count])
        db.execute(f"""
            CREATE TEMP TABLE day_facts AS
            SELECT DISTINCT s.* EXCLUDE (source_row_id, delivery_id, delivery_time),
                min(s.delivery_time) OVER (PARTITION BY {", ".join("s." + column for column in payload_columns(db, source))}) AS delivery_time
            FROM ({latest(source)}) s
            LEFT JOIN mapping m ON m.from_system = s.{system} AND m.from_reference = s.{reference}
            WHERE {payment_day} = $day::DATE
        """, {**params, "day": day})
        extra = {}
        if source == "processor_events":
            extra = {
                "not_recorded_capture_rows": NOT_RECORDED,
                "valid_effective_after_delivery_rows": FUTURE,
                "orphan_reversal_rows": f"event_type = 'REVERSAL' AND ({orphan(source)})",
            }
        elif source == "refund_events":
            extra = {"orphan_refund_rows": orphan(source)}
        else:
            extra = {"blank_bank_id_unlinked": f"{blank('bank_id')} AND NOT EXISTS (SELECT 1 FROM mapping m WHERE m.from_system = r.provider_system AND m.from_reference = r.provider_reference AND m.payment_day IS NOT NULL)"}
        metrics(db, writer, scope, source, "day_facts", extra)
        if source == "processor_events":
            processor_details(db, writer, scope, "day_facts")
            db.execute(f"""
                CREATE TEMP TABLE day_bad_capture_dates AS
                SELECT s.processor_system, s.event_id
                FROM ({delivered(source, 'effective_at', cutoff=False)}) s
                JOIN mapping m ON m.from_system = s.processor_system
                              AND m.from_reference = s.processor_reference
                WHERE m.payment_day = $day::DATE AND s.delivery_time <= $cutoff::TIMESTAMPTZ
                  AND s.event_type = 'CAPTURE' AND {utc('s.effective_at')} IS NULL
            """, {**params, "day": day})
            capture_issues(db, writer, scope, "day_facts", "day_bad_capture_dates")
            db.execute("DROP TABLE day_bad_capture_dates")
            superseded = db.execute(f"""
                SELECT count(DISTINCT (e.processor_system, e.event_id))
                FROM ({delivered('processor_events', 'effective_at')}) e
                WHERE {NOT_RECORDED} AND {valid_version()} AND EXISTS (
                    SELECT 1 FROM day_facts h
                    WHERE h.processor_system = e.processor_system AND h.event_id = e.event_id
                      AND try_cast(h.version AS BIGINT) > try_cast(e.version AS BIGINT)
                )
            """, params).fetchone()[0]
            writer.writerow([scope, source, "not_recorded_events_with_higher_version", superseded])
        db.execute("DROP TABLE day_facts")
    for table in ("day_mappings", "day_assignments", "day_gateway", "captures", "mapping", "gateway"):
        db.execute(f"DROP TABLE {table}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--day", type=date.fromisoformat, required=True)
    parser.add_argument("--c1", type=datetime.fromisoformat, required=True)
    parser.add_argument("--c2", type=datetime.fromisoformat, required=True)
    args = parser.parse_args()
    if args.c1.tzinfo is None or args.c2.tzinfo is None or args.c1 >= args.c2:
        parser.error("Provide timezone-aware cutoffs with C1 before C2")
    with duckdb.connect(config={"memory_limit": "2GB", "threads": "2", "preserve_insertion_order": "false"}) as db:
        db.execute("SET TimeZone = 'UTC'")
        db.execute(f"""
            CREATE TEMP TABLE manifest AS
            SELECT source_table, delivery_id, min({utc('delivered_at')}) AS delivery_time
            FROM {source_csv('delivery_manifests')}
            GROUP BY source_table, delivery_id
        """)
        with open(OUTPUT / "data_quality_checks.csv", "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file, lineterminator="\n")
            writer.writerow(("scope", "source", "check", "count"))
            full_release(db, writer)
            snapshot(db, writer, "D_C1", args.day, args.c1.astimezone(timezone.utc))
            snapshot(db, writer, "D_C2", args.day, args.c2.astimezone(timezone.utc))


if __name__ == "__main__":
    main()
