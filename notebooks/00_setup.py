# Databricks notebook source
# /// script
# [tool.databricks.environment]
# environment_version = "6"
# ///
# MAGIC %md
# MAGIC # 00_setup — tabelas bronze (Q2)
# MAGIC
# MAGIC Copia os CSV do Volume para tabelas Delta com **todas as colunas como texto**,
# MAGIC para preservar zeros à esquerda e valores inválidos (`not_recorded`, `2026-99-99…`).
# MAGIC
# MAGIC * `dataset = development_F` cria as tabelas `dev_*`; `dataset = full_F` cria as tabelas `full_*`.
# MAGIC * `merchant_campaigns` e `terminal_service_tickets` ficam de fora (exclusão justificada na Q1).

# COMMAND ----------

dbutils.widgets.text("dataset", "development_F")
dataset = dbutils.widgets.get("dataset")
assert dataset in ("development_F", "full_F"), "dataset tem de ser development_F ou full_F"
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
          .option("inferSchema", False)   # tudo STRING
          .csv(f"{RAW}/{src}.csv"))
    df.write.mode("overwrite").option("overwriteSchema", True).saveAsTable(f"{SCHEMA}.{tag}_{src}")
    counts[src] = spark.table(f"{SCHEMA}.{tag}_{src}").count()
    print(f"{src:22s} {counts[src]:>12,}")

# COMMAND ----------

# Contagens de referência da Q1 (docs/evidence/*/validation_report.json)
EXPECTED = {
    "dev": {"gateway_requests": 10_104, "processor_events": 20_955},
    "full": {"gateway_requests": 2_524_750, "processor_events": 5_232_927},
}
for src, n in EXPECTED[tag].items():
    assert counts[src] == n, f"{src}: {counts[src]} linhas, esperado {n}"
print("Contagens batem com a Q1.")