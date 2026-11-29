"""Measure campaign fan-out after replay collapse and terminal attribution."""

import argparse
import csv
from pathlib import Path

import duckdb

from paths import sql_path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    def source(name):
        return f"read_csv({sql_path(args.input / (name + '.csv'))}, all_varchar=true)"

    with duckdb.connect(config={"memory_limit": "2GB", "threads": "2",
                                 "preserve_insertion_order": "false"}) as db:
        db.execute("SET TimeZone = 'UTC'")
        result = db.execute(f"""
            WITH payments AS (
                SELECT DISTINCT gateway_system, gateway_reference,
                       terminal_system, terminal_id, request_timestamp
                FROM {source('gateway_requests')}
            ), attributed AS (
                SELECT p.gateway_system, p.gateway_reference,
                       try_cast(p.request_timestamp AS TIMESTAMPTZ)::DATE AS payment_day,
                       a.merchant_id, 'MER' || substr(a.terminal_system, 4) AS merchant_system
                FROM payments p
                JOIN {source('terminal_assignments')} a USING (terminal_system, terminal_id)
                WHERE p.request_timestamp >= a.valid_from
                  AND (nullif(a.valid_to, '') IS NULL OR p.request_timestamp < a.valid_to)
            ), merchant_days AS (
                SELECT payment_day, merchant_system, merchant_id, count(*) AS payments
                FROM attributed GROUP BY ALL
            ), active_campaigns AS (
                SELECT d.payment_day, d.merchant_system, d.merchant_id,
                       d.payments, count(*) AS campaigns
                FROM merchant_days d
                JOIN {source('merchant_campaigns')} c USING (merchant_system, merchant_id)
                WHERE d.payment_day BETWEEN try_cast(c.campaign_start AS DATE)
                                        AND try_cast(c.campaign_end AS DATE)
                GROUP BY ALL
            )
            , unscoped_campaigns AS (
                SELECT d.payment_day, d.merchant_system, d.merchant_id,
                       d.payments, count(*) AS campaigns
                FROM merchant_days d
                JOIN {source('merchant_campaigns')} c USING (merchant_id)
                WHERE d.payment_day BETWEEN try_cast(c.campaign_start AS DATE)
                                        AND try_cast(c.campaign_end AS DATE)
                GROUP BY ALL
            )
            SELECT (SELECT count(*) FROM payments),
                   (SELECT count(DISTINCT (gateway_system, gateway_reference)) FROM payments),
                   (SELECT count(*) FROM attributed),
                   (SELECT count(DISTINCT (gateway_system, gateway_reference)) FROM attributed),
                   coalesce(sum(payments), 0), coalesce(sum(payments * campaigns), 0),
                   (SELECT coalesce(sum(payments * campaigns), 0) FROM unscoped_campaigns)
            FROM active_campaigns
        """).fetchone()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(("replay_collapsed_rows", "distinct_payment_keys", "assigned_rows",
                         "assigned_payment_keys", "rows_with_active_campaigns", "scoped_campaign_join_rows",
                         "merchant_id_only_join_rows"))
        writer.writerow(result)
    if result[4]:
        print(f"Scoped campaign fan-out: {result[5] / result[4]:.2f}x among matched payment rows")
        print(f"Merchant-ID-only pairs per attributed row: {result[6] / result[2]:.2f}x")


if __name__ == "__main__":
    main()
