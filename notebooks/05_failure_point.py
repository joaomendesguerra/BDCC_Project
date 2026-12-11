# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %md
# MAGIC # 05_failure_point — Q5: checkpoint and injected failure
# MAGIC
# MAGIC Runs in the Q5 Job after `recon_c2` (the C2 reconciliation is already committed) and before
# MAGIC `exceptions_signoff` (exception queue and daily close final not yet published for this run).
# MAGIC
# MAGIC 1. Always appends a **checkpoint** to `workspace.bdcc_f.<output_prefix>_<tag>_recovery_evidence`: row count and
# MAGIC    order-independent hash of the C1 and C2 rows of each official output that exists, the table's
# MAGIC    latest Delta version and commit time, and the Delta version of every bronze input.
# MAGIC 2. Fails **once**: with `inject_failure = true` and no marker row for (`output_prefix`, `dataset_tag`,
# MAGIC    `failure_token`) in `workspace.bdcc_f.q5_failure_markers`, it appends the marker and raises. A Repair run or a new run with the same parameters finds the marker and passes.
# MAGIC    A new `failure_token` reproduces the failure.
# MAGIC
# MAGIC Only writes to `workspace.bdcc_f.q5_*`, never to `dev_*`/`full_*` (Q4 reads them as the reference).
# MAGIC Execution guide: `project_guide.md`

# COMMAND ----------

import json
import re
from datetime import datetime, timezone

from pyspark.sql import functions as F
from pyspark.sql import types as T

DEFAULTS = {
    "output_prefix": "q5_recovery",
    "dataset_tag": "dev",
    "payment_day": "2026-01-31",
    "inject_failure": "false",
    "failure_token": "demo1",
    "job_run_id": "",    # the Job passes {{job.run_id}}
    "task_run_id": "",   # the Job passes {{task.run_id}}
}
for k, v in DEFAULTS.items():
    dbutils.widgets.text(k, v)
P = {k: dbutils.widgets.get(k).strip() for k in DEFAULTS}
assert not any("{{" in P[k] for k in ("job_run_id", "task_run_id")), "job_run_id/task_run_id not resolved: pass them as task parameters"

PREFIX, TAG, D = P["output_prefix"], P["dataset_tag"], P["payment_day"]
INJECT = P["inject_failure"].lower()
TOKEN = P["failure_token"]

assert re.fullmatch(r"q5_[a-z0-9_]+", PREFIX), "output_prefix: q5_<letters, digits, _> (never dev_*/full_*)"
assert TAG in ("dev", "full"), "dataset_tag: dev or full"
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", D), "payment_day: YYYY-MM-DD"
assert INJECT in ("true", "false"), "inject_failure: true or false"
assert re.fullmatch(r"[A-Za-z0-9_-]+", TOKEN), "failure_token: letters, digits, _ and - only"

BRONZE = "workspace.bdcc_f"   # inputs dev_*/full_* (read-only) and the q5_* outputs


def out_table(name):
    """Q5 output table: always workspace.bdcc_f.q5_<...>_<tag>_<name>."""
    fq = f"{BRONZE}.{PREFIX}_{TAG}_{name}"
    assert fq.startswith(f"{BRONZE}.q5_"), f"refusing to write {fq}"
    return fq


EVIDENCE = out_table("recovery_evidence")
MARKERS = f"{BRONZE}.q5_failure_markers"   # one row per (output_prefix, dataset_tag, failure_token) that fired
OUTPUTS = ["reconciliation", "exception_queue", "daily_close_final"]   # the three official outputs
SOURCES = ["gateway_requests", "processor_events", "refund_events", "settlement_lines",
           "reference_mappings", "terminal_assignments", "delivery_manifests"]
CUTOFFS = ["C1", "C2"]
# Columns that could legitimately change between runs (execution timestamps). None exist in the
# current contracts; any present would be left out of the hash and listed in `detail`.
VOLATILE = {"run_ts", "run_id", "loaded_at", "ingested_at", "created_at", "updated_at", "processed_at"}

spark.conf.set("spark.sql.session.timeZone", "UTC")
print(f"output={BRONZE}.{PREFIX}_{TAG}_* dataset={TAG} day={D} inject_failure={INJECT} token={TOKEN}")

# COMMAND ----------

# MAGIC %md ## 1. Evidence table (same layout in `05_verify_recovery`)

# COMMAND ----------

EVIDENCE_SCHEMA = T.StructType([
    T.StructField("evidence_ts", T.TimestampType()),
    T.StructField("job_run_id", T.StringType()),
    T.StructField("task_run_id", T.StringType()),
    T.StructField("stage", T.StringType()),
    T.StructField("check_name", T.StringType()),
    T.StructField("output_schema", T.StringType()),
    T.StructField("reference_schema", T.StringType()),
    T.StructField("dataset_tag", T.StringType()),
    T.StructField("payment_day", T.StringType()),
    T.StructField("table_name", T.StringType()),
    T.StructField("cutoff_name", T.StringType()),
    T.StructField("row_count", T.LongType()),
    T.StructField("row_hash", T.StringType()),
    T.StructField("duplicate_keys", T.LongType()),
    T.StructField("missing_vs_reference", T.LongType()),
    T.StructField("extra_vs_reference", T.LongType()),
    T.StructField("reference_row_count", T.LongType()),
    T.StructField("reference_hash", T.StringType()),
    T.StructField("delta_version", T.LongType()),
    T.StructField("last_commit_ts", T.TimestampType()),
    T.StructField("last_operation", T.StringType()),
    T.StructField("failure_injected", T.BooleanType()),
    T.StructField("passed", T.BooleanType()),
    T.StructField("detail", T.StringType()),
])
NOW = datetime.now(timezone.utc).replace(tzinfo=None)


def ev(**kw):
    row = {f.name: None for f in EVIDENCE_SCHEMA.fields}
    row.update(evidence_ts=NOW, job_run_id=P["job_run_id"] or None, task_run_id=P["task_run_id"] or None,
               stage="checkpoint", output_schema=PREFIX, dataset_tag=TAG, payment_day=D)
    row.update(kw)
    return row


def hash_cols(df):
    return sorted(c for c in df.columns if c not in VOLATILE)


def fingerprint(fq, cutoff):
    """Row count and order-independent hash (sum of xxhash64 over the sorted columns) of one cutoff."""
    df = spark.table(fq).where(F.col("cutoff_name") == cutoff)
    cols = hash_cols(df)
    r = df.select(F.count(F.lit(1)).alias("n"),
                  F.sum(F.xxhash64(*cols).cast("decimal(38,0)")).alias("h")).first()
    return r["n"], str(r["h"] if r["h"] is not None else 0)


def last_commit(fq):
    h = spark.sql(f"DESCRIBE HISTORY {fq} LIMIT 1").first()
    return h["version"], h["timestamp"], h["operation"]

# COMMAND ----------

# MAGIC %md ## 2. Checkpoint: state of the outputs between the C2 reconciliation and the sign-off

# COMMAND ----------

fire = False
if INJECT == "true":
    marker_exists = spark.catalog.tableExists(MARKERS) and (
        spark.table(MARKERS)
        .where((F.col("output_prefix") == PREFIX) & (F.col("dataset_tag") == TAG) & (F.col("failure_token") == TOKEN))
        .limit(1).count() > 0)
    fire = not marker_exists

rows = []
for src in SOURCES:
    fq = f"{BRONZE}.{TAG}_{src}"
    v, ts, op = last_commit(fq)
    rows.append(ev(check_name="bronze_version", table_name=fq, delta_version=v, last_commit_ts=ts,
                   last_operation=op, failure_injected=fire, passed=True))

for t in OUTPUTS:
    fq = out_table(t)
    if not spark.catalog.tableExists(fq):
        for cut in CUTOFFS:
            rows.append(ev(check_name="table_fingerprint", table_name=fq, cutoff_name=cut,
                           failure_injected=fire, detail=json.dumps({"exists": False})))
        continue
    v, ts, op = last_commit(fq)
    ignored = sorted(set(spark.table(fq).columns) & VOLATILE)
    for cut in CUTOFFS:
        n, h = fingerprint(fq, cut)
        rows.append(ev(check_name="table_fingerprint", table_name=fq, cutoff_name=cut, row_count=n, row_hash=h,
                       delta_version=v, last_commit_ts=ts, last_operation=op, failure_injected=fire,
                       detail=json.dumps({"exists": True, "ignored_columns": ignored})))

# The point of the failure: the C2 reconciliation of this run must already be committed
recon = out_table("reconciliation")
c2_rows = next((r["row_count"] for r in rows
                if r["table_name"] == recon and r["cutoff_name"] == "C2"), None)
assert c2_rows, f"{recon} has no C2 rows: recon_c2 must commit before this task"

rows.append(ev(check_name="failure_injection", failure_injected=fire, passed=True,
               detail=json.dumps({"inject_failure": INJECT, "failure_token": TOKEN, "marker_table": MARKERS})))

checkpoint = spark.createDataFrame(rows, EVIDENCE_SCHEMA)
checkpoint.write.mode("append").option("mergeSchema", "true").saveAsTable(EVIDENCE)
display(checkpoint.select("check_name", "table_name", "cutoff_name", "row_count", "row_hash",
                          "delta_version", "last_commit_ts", "last_operation", "failure_injected"))

# COMMAND ----------

# MAGIC %md ## 3. Injected failure (once per output prefix, dataset and token)

# COMMAND ----------

if fire:
    (spark.createDataFrame([(PREFIX, TAG, TOKEN, P["job_run_id"] or None, P["task_run_id"] or None, NOW)],
                           "output_prefix STRING, dataset_tag STRING, failure_token STRING, "
                           "job_run_id STRING, task_run_id STRING, created_utc TIMESTAMP")
     .write.mode("append").saveAsTable(MARKERS))
    raise RuntimeError("Injected failure after C2 reconciliation commit")

print("No failure injected:", "inject_failure=false" if INJECT == "false" else f"marker exists ({MARKERS}: {PREFIX}, {TAG}, {TOKEN})")
