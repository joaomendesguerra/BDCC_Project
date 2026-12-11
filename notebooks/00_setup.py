# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %md
# MAGIC # 00_setup — bronze tables (Q2)
# MAGIC
# MAGIC Copies the CSV files from the Volume into Delta tables with **every column as text**,
# MAGIC to keep leading zeros and invalid values (`not_recorded`, `2026-99-99…`).
# MAGIC
# MAGIC * `dataset = development_F` creates the `dev_*` tables; `dataset = full_F` creates the `full_*` tables.
# MAGIC * `merchant_campaigns` and `terminal_service_tickets` are left out (exclusion justified in Q1).

# COMMAND ----------

dbutils.widgets.text("dataset", "development_F")
dataset = dbutils.widgets.get("dataset")
assert dataset in ("development_F", "full_F"), "dataset must be development_F or full_F"
tag = "dev" if dataset == "development_F" else "full"

SCHEMA = "workspace.bdcc_f"
RAW = f"/Volumes/workspace/bdcc_f/raw/{dataset}"
SOURCES = [
    "gateway_requests", "processor_events", "refund_events", "settlement_lines",
    "reference_mappings", "terminal_assignments", "delivery_manifests",
]

# COMMAND ----------

counts = {}
for src in SOURCES:
    df = (spark.read
          .option("header", True)
          .option("inferSchema", False)   # everything as STRING
          .csv(f"{RAW}/{src}.csv"))
    df.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(f"{SCHEMA}.{tag}_{src}")
    counts[src] = spark.table(f"{SCHEMA}.{tag}_{src}").count()
    print(f"{src:22s} {counts[src]:>12,}")

# COMMAND ----------

# Reference counts from Q1 (docs/evidence/*/validation_report.json)
EXPECTED = {
    "dev": {"gateway_requests": 10_104, "processor_events": 20_955},
    "full": {"gateway_requests": 2_524_750, "processor_events": 5_232_927},
}
for src, n in EXPECTED[tag].items():
    assert counts[src] == n, f"{src}: {counts[src]} rows, expected {n}"
print("Counts match Q1.")