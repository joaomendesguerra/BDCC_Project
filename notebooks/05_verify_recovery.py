# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %md
# MAGIC # 05_verify_recovery — Q5: clean vs repaired vs rerun
# MAGIC
# MAGIC Last task of the Q5 Job. Compares the three official outputs with prefix `output_prefix` with the clean
# MAGIC run with prefix `clean_prefix` (all in `workspace.bdcc_f`, as `<prefix>_<tag>_<name>`), per cutoff:
# MAGIC
# MAGIC | Output | Contract key (duplicate check) |
# MAGIC | --- | --- |
# MAGIC | `<tag>_reconciliation` | cutoff_name, payment_key, currency_cd |
# MAGIC | `<tag>_exception_queue` | cutoff_name, payment_key, currency_cd, reason |
# MAGIC | `<tag>_daily_close_final` | cutoff_name, payment_day, bank_id, currency_cd |
# MAGIC
# MAGIC * exact agreement: `EXCEPT ALL` in both directions = 0 and 0, same row count, same hash;
# MAGIC * no duplicates by contract key;
# MAGIC * C1 preserved: C1 hash at the failure checkpoint = C1 hash now = C1 hash in the clean run;
# MAGIC * same inputs: Delta versions of the bronze tables equal those recorded by the clean run;
# MAGIC * `DESCRIBE HISTORY` of the outputs (versions and operations).
# MAGIC
# MAGIC `<tag>_daily_close` is the Q2 intermediate table: the Job recomputes it, but it is not compared here.
# MAGIC When `output_prefix = clean_prefix` (clean run) it records the reference counts and hashes, after a
# MAGIC sanity check against the full-release Q3 evidence.
# MAGIC The stage is deduced, so the failed run (and its Repair) and the rerun use the same parameters:
# MAGIC `clean_reference` if `output_prefix = clean_prefix`; `after_repair` if `05_failure_point` fired the
# MAGIC injected failure in this same `job_run_id` (a Repair run keeps it); otherwise `after_rerun`.
# MAGIC Results are appended to `workspace.bdcc_f.<output_prefix>_<tag>_recovery_evidence`; the last cell fails
# MAGIC the Job unless every check passes. Only writes to `workspace.bdcc_f.q5_*`. Execution guide: `project_guide.md`

# COMMAND ----------

import json
import re
from datetime import datetime, timezone

from pyspark.sql import functions as F
from pyspark.sql import types as T

DEFAULTS = {
    "clean_prefix": "q5_clean",
    "output_prefix": "q5_recovery",
    "dataset_tag": "dev",
    "payment_day": "2026-01-31",
    "job_run_id": "",    # the Job passes {{job.run_id}}
    "task_run_id": "",   # the Job passes {{task.run_id}}
}
for k, v in DEFAULTS.items():
    dbutils.widgets.text(k, v)
P = {k: dbutils.widgets.get(k).strip() for k in DEFAULTS}
assert not any("{{" in P[k] for k in ("job_run_id", "task_run_id")), "job_run_id/task_run_id not resolved: pass them as task parameters"

CLEAN, PREFIX, TAG, D = P["clean_prefix"], P["output_prefix"], P["dataset_tag"], P["payment_day"]
IS_CLEAN = PREFIX == CLEAN

for s in (PREFIX, CLEAN):
    assert re.fullmatch(r"q5_[a-z0-9_]+", s), "output_prefix/clean_prefix: q5_<letters, digits, _> (never dev_*/full_*)"
assert TAG in ("dev", "full"), "dataset_tag: dev or full"
assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", D), "payment_day: YYYY-MM-DD"

BRONZE = "workspace.bdcc_f"   # inputs dev_*/full_* (read-only) and the q5_* outputs


def out_table(prefix, name):
    """Q5 table: always workspace.bdcc_f.q5_<...>_<tag>_<name>."""
    fq = f"{BRONZE}.{prefix}_{TAG}_{name}"
    assert fq.startswith(f"{BRONZE}.q5_"), f"refusing to use {fq}"
    return fq


EVIDENCE, CLEAN_EVIDENCE = out_table(PREFIX, "recovery_evidence"), out_table(CLEAN, "recovery_evidence")


def deduce_stage():
    """clean_reference: output_prefix = clean_prefix.
    after_repair: 05_failure_point fired the injected failure in this same job_run_id (a Repair run keeps it).
    after_rerun: otherwise (a new run with the same parameters, the failure marker already exists)."""
    if IS_CLEAN:
        return "clean_reference"
    if P["job_run_id"] and spark.catalog.tableExists(EVIDENCE):
        fired = (spark.table(EVIDENCE)
                 .where((F.col("stage") == "checkpoint") & (F.col("check_name") == "failure_injection")
                        & (F.col("job_run_id") == P["job_run_id"]) & F.col("failure_injected"))
                 .count())
        if fired > 0:
            return "after_repair"
    return "after_rerun"


STAGE = deduce_stage()
KEYS = {
    "reconciliation": ["cutoff_name", "payment_key", "currency_cd"],
    "exception_queue": ["cutoff_name", "payment_key", "currency_cd", "reason"],
    "daily_close_final": ["cutoff_name", "payment_day", "bank_id", "currency_cd"],
}
SOURCES = ["gateway_requests", "processor_events", "refund_events", "settlement_lines",
           "reference_mappings", "terminal_assignments", "delivery_manifests"]
CUTOFFS = ["C1", "C2"]
# Same list as 05_failure_point: execution-time columns left out of the comparison if present
VOLATILE = {"run_ts", "run_id", "loaded_at", "ingested_at", "created_at", "updated_at", "processed_at"}

spark.conf.set("spark.sql.session.timeZone", "UTC")
print(f"stage={STAGE} output={BRONZE}.{PREFIX}_{TAG}_* reference={BRONZE}.{CLEAN}_{TAG}_* dataset={TAG} day={D}")

# COMMAND ----------

# MAGIC %md ## 1. Helpers (evidence layout identical to `05_failure_point`)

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
rows = []


def ev(**kw):
    row = {f.name: None for f in EVIDENCE_SCHEMA.fields}
    row.update(evidence_ts=NOW, job_run_id=P["job_run_id"] or None, task_run_id=P["task_run_id"] or None,
               stage=STAGE, output_schema=PREFIX, reference_schema=None if IS_CLEAN else CLEAN,
               dataset_tag=TAG, payment_day=D)
    row.update(kw)
    rows.append(row)


def hash_cols(df):
    return sorted(c for c in df.columns if c not in VOLATILE)


def cut(fq, cutoff):
    return spark.table(fq).where(F.col("cutoff_name") == cutoff)


def fingerprint(df):
    """Row count and order-independent hash (sum of xxhash64 over the sorted columns)."""
    r = df.select(F.count(F.lit(1)).alias("n"),
                  F.sum(F.xxhash64(*hash_cols(df)).cast("decimal(38,0)")).alias("h")).first()
    return r["n"], str(r["h"] if r["h"] is not None else 0)


def duplicates(df, key):
    return df.groupBy(*key).count().where("count > 1").count()


def last_commit(fq):
    h = spark.sql(f"DESCRIBE HISTORY {fq} LIMIT 1").first()
    return h["version"], h["timestamp"], h["operation"]

# COMMAND ----------

# MAGIC %md ## 2. Same inputs: Delta versions of the bronze tables

# COMMAND ----------

bronze_now = {}
for src in SOURCES:
    fq = f"{BRONZE}.{TAG}_{src}"
    bronze_now[fq] = last_commit(fq)

clean_bronze = {}
if not IS_CLEAN:
    assert spark.catalog.tableExists(CLEAN_EVIDENCE), f"{CLEAN_EVIDENCE} not found: run the clean Job first"
    latest_clean = (spark.table(CLEAN_EVIDENCE)
                    .where((F.col("stage") == "clean_reference") & (F.col("check_name") == "bronze_version")
                           & (F.col("dataset_tag") == TAG) & (F.col("payment_day") == D))
                    .orderBy(F.col("evidence_ts").desc()).collect())
    for r in latest_clean:
        clean_bronze.setdefault(r["table_name"], r["delta_version"])

for fq, (v, ts, op) in bronze_now.items():
    ref = clean_bronze.get(fq)
    ev(check_name="bronze_version", table_name=fq, delta_version=v, last_commit_ts=ts, last_operation=op,
       passed=True if IS_CLEAN else (ref == v),
       detail=None if IS_CLEAN else json.dumps({"clean_delta_version": ref}))

# COMMAND ----------

# MAGIC %md ## 3. Fingerprints, duplicates and exact agreement with the clean run (`EXCEPT ALL` both ways)

# COMMAND ----------

ignored_cols = {}
for t, key in KEYS.items():
    fq = out_table(PREFIX, t)
    ref_fq = out_table(CLEAN, t)
    assert spark.catalog.tableExists(fq), f"{fq} not found"
    v, ts, op = last_commit(fq)
    ignored_cols[t] = sorted(set(spark.table(fq).columns) & VOLATILE)
    for c in CUTOFFS:
        df = cut(fq, c)
        n, h = fingerprint(df)
        dup = duplicates(df, key)
        if IS_CLEAN:
            ev(check_name="table_fingerprint", table_name=fq, cutoff_name=c, row_count=n, row_hash=h,
               duplicate_keys=dup, delta_version=v, last_commit_ts=ts, last_operation=op,
               passed=(dup == 0 and n > 0), detail=json.dumps({"ignored_columns": ignored_cols[t]}))
            continue
        assert spark.catalog.tableExists(ref_fq), f"{ref_fq} not found: run the clean Job first"
        ref = cut(ref_fq, c)
        cols = hash_cols(df)
        same_cols = cols == hash_cols(ref)
        if same_cols:
            missing = ref.select(*cols).exceptAll(df.select(*cols)).count()   # in clean, not here
            extra = df.select(*cols).exceptAll(ref.select(*cols)).count()     # here, not in clean
        else:
            missing = extra = None
        rn, rh = fingerprint(ref)
        ok = same_cols and missing == 0 and extra == 0 and dup == 0 and n == rn and h == rh and n > 0
        ev(check_name="table_fingerprint", table_name=fq, cutoff_name=c, row_count=n, row_hash=h,
           duplicate_keys=dup, missing_vs_reference=missing, extra_vs_reference=extra,
           reference_row_count=rn, reference_hash=rh, delta_version=v, last_commit_ts=ts,
           last_operation=op, passed=ok,
           detail=json.dumps({"ignored_columns": ignored_cols[t], "same_columns": same_cols}))

print("Columns ignored in the comparison:", ignored_cols)

# COMMAND ----------

# MAGIC %md ## 4. C1 preserved: checkpoint before the failure = now = clean

# COMMAND ----------

if not IS_CLEAN:
    ckpt = (spark.table(EVIDENCE)
            .where((F.col("stage") == "checkpoint") & (F.col("check_name") == "table_fingerprint")
                   & F.col("failure_injected") & (F.col("cutoff_name") == "C1")
                   & (F.col("dataset_tag") == TAG) & (F.col("payment_day") == D))
            .orderBy(F.col("evidence_ts").desc()).collect())
    at_failure = {}
    for r in ckpt:
        at_failure.setdefault(r["table_name"], r)   # latest failed checkpoint per table
    assert at_failure, "no checkpoint with an injected failure for this output_prefix"
    now = {r["table_name"]: r for r in rows if r["check_name"] == "table_fingerprint" and r["cutoff_name"] == "C1"}
    for t in KEYS:
        fq = out_table(PREFIX, t)
        c, n = at_failure.get(fq), now[fq]
        published = c is not None and c["row_hash"] is not None
        # A table not yet published at the failure point has no C1 snapshot to compare with
        ok = (n["row_hash"] == n["reference_hash"]) and (not published or c["row_hash"] == n["row_hash"])
        ev(check_name="c1_preserved", table_name=fq, cutoff_name="C1", row_count=n["row_count"],
           row_hash=n["row_hash"], reference_row_count=n["reference_row_count"],
           reference_hash=n["reference_hash"], passed=ok,
           detail=json.dumps({"checkpoint_job_run_id": c["job_run_id"] if c else None,
                              "checkpoint_task_run_id": c["task_run_id"] if c else None,
                              "checkpoint_row_count": c["row_count"] if published else None,
                              "checkpoint_hash": c["row_hash"] if published else None,
                              "published_at_checkpoint": published}))

# COMMAND ----------

# MAGIC %md ## 5. Sanity check of the clean run against the Q3 reference (full release, D = 2026-01-31)

# COMMAND ----------

# Sign-off for D from the full-release Q3 evidence: (bank, currency) -> (rows C1, blocking C1, rows C2, blocking C2)
Q3_FULL = {
    ("BANK01", "EUR"): (60451, 2586, 60180, 6664), ("BANK01", "GBP"): (9933, 476, 9889, 1098),
    ("BANK02", "EUR"): (60905, 2419, 60760, 6575), ("BANK02", "GBP"): (9823, 398, 9846, 1097),
    ("BANK03", "EUR"): (60925, 2587, 60690, 6819), ("BANK03", "GBP"): (9873, 472, 9823, 1148),
    ("BANK04", "EUR"): (59840, 2465, 59699, 6601), ("BANK04", "GBP"): (9825, 376, 9843, 1113),
    ("BANK05", "EUR"): (12425, 0, 12425, 0),
}
Q3_QUEUE_D = {"C1": (47739, 11779), "C2": (31115, 31115)}   # cases, blocking cases for D

if IS_CLEAN and TAG == "full" and D == "2026-01-31":
    mismatches = []
    dcf = spark.table(out_table(PREFIX, "daily_close_final")).where(F.col("payment_day") == D).collect()
    got = {(r["cutoff_name"], r["bank_id"], r["currency_cd"]): r for r in dcf}
    if len(got) != 2 * len(Q3_FULL):
        mismatches.append(f"daily_close_final has {len(got)} closes for D, expected {2 * len(Q3_FULL)}")
    for (bank, ccy), (r1, b1, r2, b2) in Q3_FULL.items():
        for c, n_rows, blocking in (("C1", r1, b1), ("C2", r2, b2)):
            r = got.get((c, bank, ccy))
            decision = "SIGN_OFF" if blocking == 0 else "HOLD"
            if r is None or (r["n_rows"], r["blocking_case_count"], r["sign_off_decision"]) != (n_rows, blocking, decision):
                mismatches.append(f"{c} {bank}/{ccy}: got {None if r is None else (r['n_rows'], r['blocking_case_count'], r['sign_off_decision'])}, "
                                  f"expected {(n_rows, blocking, decision)}")
    q = (spark.table(out_table(PREFIX, "exception_queue")).where(F.col("payment_day") == D)
         .groupBy("cutoff_name").agg(F.count(F.lit(1)).alias("cases"),
                                     F.sum(F.col("is_blocking").cast("long")).alias("blocking"))
         .collect())
    if sorted(r["cutoff_name"] for r in q) != CUTOFFS:
        mismatches.append(f"queue for D has cutoffs {sorted(r['cutoff_name'] for r in q)}, expected {CUTOFFS}")
    for r in q:
        if (r["cases"], r["blocking"]) != Q3_QUEUE_D.get(r["cutoff_name"]):
            mismatches.append(f"queue {r['cutoff_name']} for D: got {(r['cases'], r['blocking'])}, "
                              f"expected {Q3_QUEUE_D.get(r['cutoff_name'])}")
    # Stop before writing any evidence if the clean run does not reproduce the reported Q3 numbers
    assert not mismatches, "Clean run differs from the full-release Q3 reference:\n" + "\n".join(mismatches)
    ev(check_name="q3_sanity", table_name=out_table(PREFIX, "daily_close_final"), passed=True,
       detail=json.dumps({"closes": len(got), "queue_for_D": Q3_QUEUE_D}))
    print("Clean run matches the full-release Q3 reference.")

# COMMAND ----------

# MAGIC %md ## 6. Delta history of the outputs (versions and operations)

# COMMAND ----------

for t in KEYS:
    fq = out_table(PREFIX, t)
    hist = spark.sql(f"DESCRIBE HISTORY {fq}").select("version", "timestamp", "operation", "operationParameters")
    display(hist.withColumn("table_name", F.lit(fq)))
    for h in hist.orderBy("version").collect():
        ev(check_name="table_history", table_name=fq, delta_version=h["version"], last_commit_ts=h["timestamp"],
           last_operation=h["operation"], passed=True, detail=json.dumps(h["operationParameters"]))

# COMMAND ----------

# MAGIC %md ## 7. Save evidence and fail the Job unless every check passed

# COMMAND ----------

result = spark.createDataFrame(rows, EVIDENCE_SCHEMA)
result.write.mode("append").option("mergeSchema", "true").saveAsTable(EVIDENCE)

display(result.where("check_name <> 'table_history'")
        .select("stage", "check_name", "table_name", "cutoff_name", "row_count", "reference_row_count",
                "duplicate_keys", "missing_vs_reference", "extra_vs_reference", "row_hash", "reference_hash",
                "delta_version", "passed", "detail")
        .orderBy("check_name", "table_name", "cutoff_name"))

failed = [(r["check_name"], r["table_name"], r["cutoff_name"]) for r in rows if r["passed"] is not True]
assert not failed, f"Recovery verification failed ({STAGE}): {failed}"
print(f"{STAGE}: all {len(rows)} checks passed.")
