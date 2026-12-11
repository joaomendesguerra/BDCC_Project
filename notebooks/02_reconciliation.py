# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %md
# MAGIC # 02_reconciliation — Q2: expected vs settled
# MAGIC
# MAGIC Builds, for **one cutoff**, the `<tag>_reconciliation` table (one row per cutoff, payment and currency)
# MAGIC and the `<tag>_daily_close` table (totals per cutoff, day, bank and currency).
# MAGIC Run twice per dataset: `cutoff_name = C1` and `cutoff_name = C2`.
# MAGIC The cutoff time is derived from `payment_day` (C1 = D+1 08:00 UTC, C2 = D+2 08:00 UTC), so
# MAGIC a mismatched name and time can never be written.
# MAGIC
# MAGIC Rules (Finance's Close Policy + Q1 evidence in `docs/evidence/`):
# MAGIC 1. Only records delivered (manifest) **and** effective by the cutoff are included.
# MAGIC 2. Keys always carry their issuing system.
# MAGIC 3. A replay counts once.
# MAGIC 4. Highest available version wins; different payloads at the same version = conflict (`dq_issue`).
# MAGIC 5. Expected = captures − effective reversals − completed refunds (each adjustment linked to one eligible capture).
# MAGIC 6. Settled = sum of distinct postings (the provider already supplies the sign).
# MAGIC 7. Day = UTC date of the request; bank = terminal assignment in force at the request.
# MAGIC 8. Settlement without a mapping = UNLINKED, day = booking_date, bank = bank_id or UNKNOWN.
# MAGIC
# MAGIC `dq_reasons` says why a row has `dq_issue = true`, and `source_row_ids` includes the raw rows that caused the issue.

# COMMAND ----------

import re
from datetime import date, timedelta

spark.conf.set("spark.sql.session.timeZone", "UTC")

DEFAULTS = {
    "dataset_tag": "dev",
    "payment_day": "2026-01-31",
    "window_start": "2026-01-25",
    "cutoff_name": "C1",
    "output_prefix": "",   # Q5: prefix of the output tables in bdcc_f ("" = dev_*/full_*); bronze is always read from bdcc_f
}
for k, v in DEFAULTS.items():
    dbutils.widgets.text(k, v)

TAG = dbutils.widgets.get("dataset_tag")
D = dbutils.widgets.get("payment_day")
W0 = dbutils.widgets.get("window_start")
CUT = dbutils.widgets.get("cutoff_name")
PREFIX = dbutils.widgets.get("output_prefix").strip()

assert TAG in ("dev", "full"), "dataset_tag: dev or full"
assert CUT in ("C1", "C2"), "cutoff_name: C1 or C2"
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", D) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", W0)
assert W0 <= D, "window_start must be <= payment_day"
assert PREFIX == "" or re.fullmatch(r"q5_[a-z0-9_]+", PREFIX), "output_prefix: empty or q5_<letters, digits, _>"


def in_job():
    """Q5: True when the notebook runs as a Job task (job parameter or run context present)."""
    try:
        dbutils.widgets.get("inject_failure")
        return True
    except Exception:
        pass
    try:
        return dbutils.notebook.entry_point.getDbutils().notebook().getContext().jobId().isDefined()
    except Exception:
        return False


# Q5: a Job only writes to workspace.bdcc_f.q5_* (Q4 reads dev_*/full_* as the reference)
assert not (in_job() and PREFIX == ""), "Job runs must set output_prefix (q5_...), never write dev_*/full_*"

# Cutoff time derived from the day and the name: C1 = D+1 08:00 UTC, C2 = D+2 08:00 UTC
TS = (date.fromisoformat(D) + timedelta(days={"C1": 1, "C2": 2}[CUT])).isoformat() + "T08:00:00Z"

SCHEMA = "workspace.bdcc_f"
# Each run replaces only its own cutoff and its own window of days
SCOPE = f"cutoff_name = '{CUT}' AND payment_day BETWEEN DATE '{W0}' AND DATE '{D}'"


def T(src):
    return f"{SCHEMA}.{TAG}_{src}"


def out_table(name):
    """Q5: output table; with a prefix (Job) always workspace.bdcc_f.q5_<...>_<tag>_<name>."""
    fq = f"{SCHEMA}.{PREFIX + '_' if PREFIX else ''}{TAG}_{name}"
    assert not in_job() or fq.startswith(f"{SCHEMA}.q5_"), f"refusing to write {fq} from a Job"
    return fq


def view(name, sql):
    spark.sql(sql).createOrReplaceTempView(name)
    return spark.table(name)


print(f"dataset={TAG} day={D} window={W0}..{D} cutoff={CUT} {TS}")

# COMMAND ----------

# MAGIC %md ## 1. Available at the cutoff, replays and versions (rules 1, 3, 4)

# COMMAND ----------

TRANSPORT = {"source_row_id", "delivery_id"}


def available(src, ts_col):
    """Rows delivered (manifest) and effective by the cutoff. Invalid timestamp -> NULL -> excluded."""
    return f"""
      SELECT s.* FROM {T(src)} s
      JOIN {T('delivery_manifests')} m
        ON m.source_table = '{src}' AND m.delivery_id = s.delivery_id
      WHERE try_cast(m.delivered_at AS TIMESTAMP) <= TIMESTAMP '{TS}'
        AND try_cast(s.{ts_col} AS TIMESTAMP) <= TIMESTAMP '{TS}'"""


def latest(src, key):
    """One record per payload (a replay counts once), highest version, conflict flag."""
    cols = ", ".join(c for c in spark.table(T(src)).columns if c not in TRANSPORT)
    k = ", ".join(key)
    return f"""
      WITH a AS ({available(src, 'effective_at')}),
      payloads AS (
        SELECT {cols}, collect_set(source_row_id) AS source_row_ids
        FROM a GROUP BY {cols}),
      ranked AS (
        SELECT *, dense_rank() OVER (PARTITION BY {k} ORDER BY CAST(version AS INT) DESC) AS rk
        FROM payloads WHERE try_cast(version AS INT) > 0)
      SELECT {cols}, source_row_ids, count(*) OVER (PARTITION BY {k}) > 1 AS is_conflict
      FROM ranked WHERE rk = 1"""


view("pe", latest("processor_events", ["processor_system", "event_id"]))
view("rf", latest("refund_events", ["processor_system", "refund_id"]))
view("st", latest("settlement_lines", ["provider_system", "posting_id"]))
view("mp", latest("reference_mappings", ["mapping_system", "mapping_id"]))

# Captures delivered with an invalid effective_at: they do not count, but stay visible with their raw IDs
view("bad_ts", f"""
  SELECT s.processor_system, s.processor_reference,
         collect_set(s.source_row_id) AS source_row_ids
  FROM {T('processor_events')} s
  JOIN {T('delivery_manifests')} m
    ON m.source_table = 'processor_events' AND m.delivery_id = s.delivery_id
  WHERE try_cast(m.delivered_at AS TIMESTAMP) <= TIMESTAMP '{TS}'
    AND s.event_type = 'CAPTURE'
    AND try_cast(s.effective_at AS TIMESTAMP) IS NULL
  GROUP BY s.processor_system, s.processor_reference""")

# COMMAND ----------

# MAGIC %md ## 2. Payments, day and bank (rules 2, 7)

# COMMAND ----------

view("gw", f"""
  SELECT gateway_system, gateway_reference, terminal_system, terminal_id, currency_cd,
         CAST(request_timestamp AS TIMESTAMP) AS request_ts,
         collect_set(source_row_id) AS source_row_ids
  FROM ({available('gateway_requests', 'request_timestamp')})
  GROUP BY gateway_system, gateway_reference, terminal_system, terminal_id, currency_cd,
           CAST(request_timestamp AS TIMESTAMP)""")

payments = view("payments", f"""
  SELECT g.gateway_system, g.gateway_reference, g.currency_cd AS request_currency,
         to_date(g.request_ts) AS payment_day, t.acquiring_bank_id,
         CASE WHEN t.source_row_id IS NULL THEN g.source_row_ids
              ELSE array_union(g.source_row_ids, array(t.source_row_id)) END AS source_row_ids
  FROM gw g
  LEFT JOIN ({available('terminal_assignments', 'valid_from')}) t
    ON t.terminal_system = g.terminal_system AND t.terminal_id = g.terminal_id
   AND g.request_ts >= CAST(t.valid_from AS TIMESTAMP)
   AND g.request_ts <  CAST(t.valid_to AS TIMESTAMP)
  WHERE to_date(g.request_ts) BETWEEN DATE '{W0}' AND DATE '{D}'""")

# Check: one row per payment and every payment has a bank
chk = spark.sql("""
  SELECT count(*) AS n_rows,
         count(DISTINCT gateway_system, gateway_reference) AS n_keys,
         count_if(acquiring_bank_id IS NULL) AS n_no_bank
  FROM payments""").first()
print(chk)
assert chk.n_rows == chk.n_keys, "duplicate payment: gateway with 2 payloads or terminal with 2 assignments"

# COMMAND ----------

# MAGIC %md ## 3. Mappings: processor/settlement -> payment (unique target only)

# COMMAND ----------

view("links", """
  SELECT from_system, from_reference,
         min(gateway_system) AS gateway_system, min(gateway_reference) AS gateway_reference,
         flatten(collect_list(source_row_ids)) AS map_row_ids
  FROM mp WHERE NOT is_conflict
  GROUP BY from_system, from_reference
  HAVING count(DISTINCT gateway_system, gateway_reference) = 1""")

view("bad_gw", """
  SELECT l.gateway_system, l.gateway_reference,
         flatten(collect_list(b.source_row_ids)) AS row_ids
  FROM bad_ts b JOIN links l
    ON l.from_system = b.processor_system AND l.from_reference = b.processor_reference
  GROUP BY l.gateway_system, l.gateway_reference""")

# COMMAND ----------

# MAGIC %md ## 4. Expected (rule 5)
# MAGIC
# MAGIC Every reversal and completed refund must point to **one** eligible capture
# MAGIC (`related_event_id` / `capture_event_id`). Conflicting capture or invalid amount: the amount is left out
# MAGIC and the row gets the reason. Adjustment without an eligible capture: not applied, kept with the reason and IDs.

# COMMAND ----------

view("expected", """
  WITH caps AS (SELECT * FROM pe WHERE event_type = 'CAPTURE'),
  cap_ids AS (   -- one row per capture, even with conflicting variants
    SELECT processor_system, event_id,
           bool_or(is_conflict OR try_cast(amount_minor AS BIGINT) IS NULL) AS unusable
    FROM caps GROUP BY processor_system, event_id),
  revs AS (
    SELECT r.*, c.event_id IS NULL AS parent_missing, coalesce(c.unusable, false) AS parent_unusable
    FROM pe r
    LEFT JOIN cap_ids c ON c.processor_system = r.processor_system AND c.event_id = r.related_event_id
    WHERE r.event_type = 'REVERSAL'),
  refunds AS (
    SELECT f.*, c.event_id IS NULL AS parent_missing, coalesce(c.unusable, false) AS parent_unusable
    FROM rf f
    LEFT JOIN cap_ids c ON c.processor_system = f.processor_system AND c.event_id = f.capture_event_id
    WHERE f.refund_status = 'COMPLETED'),
  moves AS (
    SELECT processor_system, processor_reference, currency_cd,
           CASE WHEN is_conflict THEN 0 ELSE coalesce(try_cast(amount_minor AS BIGINT), 0) END AS amount,
           CASE WHEN is_conflict THEN 'CAPTURE_VERSION_CONFLICT'
                WHEN try_cast(amount_minor AS BIGINT) IS NULL THEN 'CAPTURE_AMOUNT_INVALID' END AS reason,
           CAST(settlement_due_at AS TIMESTAMP) AS due, source_row_ids
    FROM caps
    UNION ALL
    SELECT processor_system, processor_reference, currency_cd,
           CASE WHEN is_conflict OR parent_missing OR parent_unusable THEN 0 ELSE -try_cast(amount_minor AS BIGINT) END,
           CASE WHEN is_conflict THEN 'REVERSAL_VERSION_CONFLICT'
                WHEN parent_missing THEN 'REVERSAL_CAPTURE_NOT_ELIGIBLE'
                WHEN parent_unusable THEN 'REVERSAL_CAPTURE_UNUSABLE' END,
           CAST(NULL AS TIMESTAMP), source_row_ids
    FROM revs
    UNION ALL
    SELECT processor_system, processor_reference, currency_cd,
           CASE WHEN is_conflict OR parent_missing OR parent_unusable THEN 0 ELSE -try_cast(amount_minor AS BIGINT) END,
           CASE WHEN is_conflict THEN 'REFUND_VERSION_CONFLICT'
                WHEN parent_missing THEN 'REFUND_CAPTURE_NOT_ELIGIBLE'
                WHEN parent_unusable THEN 'REFUND_CAPTURE_UNUSABLE' END,
           CAST(NULL AS TIMESTAMP), source_row_ids
    FROM refunds)
  SELECT l.gateway_system, l.gateway_reference, m.currency_cd,
         sum(m.amount) AS expected_amount_minor,
         max(m.due) AS settlement_due_at,
         array_distinct(collect_list(m.reason)) AS reasons,
         concat(flatten(collect_list(m.source_row_ids)), flatten(collect_list(l.map_row_ids))) AS row_ids
  FROM moves m
  JOIN links l ON l.from_system = m.processor_system AND l.from_reference = m.processor_reference
  GROUP BY l.gateway_system, l.gateway_reference, m.currency_cd""")

# COMMAND ----------

# MAGIC %md ## 5. Settled and unlinked (rules 6, 8)

# COMMAND ----------

view("settled", """
  SELECT l.gateway_system, l.gateway_reference, s.currency_cd,
         sum(CASE WHEN s.is_conflict THEN 0 ELSE CAST(s.signed_amount_minor AS BIGINT) END)
           AS settled_amount_minor,
         array_distinct(collect_list(CASE WHEN s.is_conflict THEN 'SETTLEMENT_VERSION_CONFLICT' END))
           AS reasons,
         concat(flatten(collect_list(s.source_row_ids)), flatten(collect_list(l.map_row_ids))) AS row_ids
  FROM st s
  JOIN links l ON l.from_system = s.provider_system AND l.from_reference = s.provider_reference
  GROUP BY l.gateway_system, l.gateway_reference, s.currency_cd""")

view("unlinked", f"""
  SELECT s.provider_system, s.provider_reference, s.currency_cd,
         CAST(s.booking_date AS DATE) AS payment_day,
         coalesce(nullif(trim(s.bank_id), ''), 'UNKNOWN') AS acquiring_bank_id,
         sum(CASE WHEN s.is_conflict THEN 0
                  ELSE CAST(s.signed_amount_minor AS BIGINT) END) AS settled_amount_minor,
         array_distinct(collect_list(
           CASE WHEN s.is_conflict THEN 'SETTLEMENT_VERSION_CONFLICT' END)) AS reasons,
         flatten(collect_list(s.source_row_ids)) AS row_ids
  FROM st s
  LEFT ANTI JOIN links l
    ON l.from_system = s.provider_system AND l.from_reference = s.provider_reference
  WHERE CAST(s.booking_date AS DATE) BETWEEN DATE '{W0}' AND DATE '{D}'
  GROUP BY s.provider_system, s.provider_reference, s.currency_cd,
           CAST(s.booking_date AS DATE), coalesce(nullif(trim(s.bank_id), ''), 'UNKNOWN')""")

# COMMAND ----------

# MAGIC %md ## 6. Reconciliation and status

# COMMAND ----------

recon = view("recon", f"""
  WITH money AS (
    SELECT coalesce(e.gateway_system, s.gateway_system) AS gateway_system,
           coalesce(e.gateway_reference, s.gateway_reference) AS gateway_reference,
           coalesce(e.currency_cd, s.currency_cd) AS currency_cd,
           coalesce(e.expected_amount_minor, 0) AS expected_amount_minor,
           coalesce(s.settled_amount_minor, 0) AS settled_amount_minor,
           e.settlement_due_at,
           concat(coalesce(e.reasons, array()), coalesce(s.reasons, array())) AS reasons,
           concat(coalesce(e.row_ids, array()), coalesce(s.row_ids, array())) AS row_ids
    FROM expected e
    FULL OUTER JOIN settled s
      ON e.gateway_system = s.gateway_system AND e.gateway_reference = s.gateway_reference
     AND e.currency_cd = s.currency_cd),
  linked AS (
    SELECT concat(p.gateway_system, '|', p.gateway_reference) AS payment_key,
           coalesce(m.currency_cd, p.request_currency) AS currency_cd,
           p.payment_day,
           coalesce(p.acquiring_bank_id, 'UNKNOWN') AS acquiring_bank_id,
           coalesce(m.expected_amount_minor, 0) AS expected_amount_minor,
           coalesce(m.settled_amount_minor, 0) AS settled_amount_minor,
           m.settlement_due_at,
           concat(coalesce(m.reasons, array()),
                  CASE WHEN b.gateway_reference IS NOT NULL
                       THEN array('CAPTURE_INVALID_EFFECTIVE_AT') ELSE array() END) AS dq_reasons,
           false AS is_unlinked,
           concat(p.source_row_ids, coalesce(m.row_ids, array()), coalesce(b.row_ids, array()))
             AS source_row_ids
    FROM payments p
    LEFT JOIN money m
      ON m.gateway_system = p.gateway_system AND m.gateway_reference = p.gateway_reference
    LEFT JOIN bad_gw b
      ON b.gateway_system = p.gateway_system AND b.gateway_reference = p.gateway_reference
    WHERE m.gateway_reference IS NOT NULL OR b.gateway_reference IS NOT NULL),
  unl AS (
    SELECT concat(provider_system, '|', provider_reference) AS payment_key, currency_cd,
           payment_day, acquiring_bank_id,
           CAST(0 AS BIGINT) AS expected_amount_minor, settled_amount_minor,
           CAST(NULL AS TIMESTAMP) AS settlement_due_at,
           reasons AS dq_reasons, true AS is_unlinked, row_ids AS source_row_ids
    FROM unlinked),
  allrows AS (SELECT * FROM linked UNION ALL SELECT * FROM unl)
  SELECT '{CUT}' AS cutoff_name, TIMESTAMP '{TS}' AS cutoff_ts,
         payment_key, currency_cd, payment_day, acquiring_bank_id,
         expected_amount_minor, settled_amount_minor,
         expected_amount_minor - settled_amount_minor AS outstanding_amount_minor,
         settlement_due_at,
         CASE WHEN is_unlinked THEN 'UNLINKED'
              WHEN expected_amount_minor = settled_amount_minor THEN 'MATCHED'
              WHEN expected_amount_minor < settled_amount_minor THEN 'OVERSETTLED'
              WHEN TIMESTAMP '{TS}' < settlement_due_at THEN 'PENDING'
              ELSE 'OVERDUE' END AS status,
         size(array_distinct(dq_reasons)) > 0 AS dq_issue,
         array_sort(array_distinct(dq_reasons)) AS dq_reasons,
         array_sort(array_distinct(source_row_ids)) AS source_row_ids
  FROM allrows""")

dups = spark.sql("""
  SELECT payment_key, currency_cd, count(*) AS n FROM recon
  GROUP BY payment_key, currency_cd HAVING count(*) > 1""").count()
assert dups == 0, f"{dups} duplicate keys in the reconciliation"

bad_scope = recon.where(f"NOT (payment_day BETWEEN DATE '{W0}' AND DATE '{D}')").count()
assert bad_scope == 0, "rows outside the window: replaceWhere would fail"

# COMMAND ----------

# MAGIC %sql
# MAGIC SELECT count(*) AS total_conflicts,
# MAGIC        count_if(NOT EXISTS (
# MAGIC          SELECT 1 FROM links l
# MAGIC          WHERE l.from_system = st.provider_system
# MAGIC            AND l.from_reference = st.provider_reference)) AS conflits_without_link
# MAGIC FROM st
# MAGIC WHERE is_conflict

# COMMAND ----------

# MAGIC %md ## 7. Write without duplicating (replaceWhere by cutoff and window)

# COMMAND ----------

(recon.write.format("delta").mode("overwrite")
   .option("replaceWhere", SCOPE)
   .option("mergeSchema", "true")   # accepts new columns without deleting the other cutoffs
   .saveAsTable(out_table("reconciliation")))

# COMMAND ----------

# MAGIC %md ## 8. Daily close (totals per day, bank and currency)

# COMMAND ----------

close = spark.sql(f"""
  SELECT cutoff_name, payment_day, acquiring_bank_id AS bank_id, currency_cd,
         sum(expected_amount_minor) AS expected_total_minor,
         sum(settled_amount_minor) AS settled_total_minor,
         sum(outstanding_amount_minor) AS outstanding_total_minor,
         count(*) AS n_rows,
         -- rows with a data-quality issue count only in n_dq_issue (their status is not reliable)
         count_if(status = 'MATCHED' AND NOT dq_issue) AS n_matched,
         count_if(status = 'PENDING' AND NOT dq_issue) AS n_pending,
         count_if(status = 'OVERDUE' AND NOT dq_issue) AS n_overdue,
         count_if(status = 'OVERSETTLED' AND NOT dq_issue) AS n_oversettled,
         count_if(status = 'UNLINKED' AND NOT dq_issue) AS n_unlinked,
         count_if(dq_issue) AS n_dq_issue
  FROM {out_table("reconciliation")}
  WHERE {SCOPE}
  GROUP BY cutoff_name, payment_day, acquiring_bank_id, currency_cd""")

bad = close.where("n_rows <> n_matched + n_pending + n_overdue + n_oversettled + n_unlinked + n_dq_issue").count()
assert bad == 0, "status counts do not add up to the total number of rows"

(close.write.format("delta").mode("overwrite")
   .option("replaceWhere", SCOPE)
   .option("mergeSchema", "true")   # accepts new columns without deleting the other cutoffs
   .saveAsTable(out_table("daily_close")))

display(close.where(f"payment_day = DATE '{D}'").orderBy("bank_id", "currency_cd"))