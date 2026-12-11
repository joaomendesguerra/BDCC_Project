# BDCC Project Guide

Group F · Payment reconciliation · NOVA IMS

The project reconstructs the close for 31 January 2026 at two cutoffs. C1 is 1 February at 08:00 UTC and C2 is 2 February at 08:00 UTC. The investigation window covers 25–31 January. The accompanying report explains the decisions and results.

## Group members

| Name | Student number |
| --- | --- |
| João Guerra | 20260652 |
| Diogo Dias | 20260507 |
| Laura Estevens | 20260514 |
| Filipa Balasteiro | 20260667 |
| Pedro Correia | 20260638 |
| Marta Rosas | 20260651 |

## Repository layout

| Location | Contents |
| --- | --- |
| [`data/`](data/) | Data dictionary and development extract. The full release is supplied separately. |
| [`validation/`](validation/) | Dockerfiles and source validation for Q1. |
| [`notebooks/`](notebooks/) | Databricks pipeline, checks, payment trace and benchmark. |
| [`jobs/`](jobs/) | Databricks Job definition for the Q5 recovery demonstration. |
| [`docs/evidence/`](docs/evidence/) | Validation outputs, close and trace exports, benchmark timings and recovery records. |

## Q1 source validation

Extract the Group F CSVs to `data/development_F/` and `data/full_F/` (nine files each). Every command below runs from the repository root, reads the input folder without changing it and needs an empty output folder. The examples use the full release; replace `full_F` with `development_F` for the development extract.

**Option A: all checks in one run (Python 3.12 and DuckDB).**

```bash
python -m pip install duckdb==1.4.4
python validation/run_all.py data/full_F q1-output/full_F
```

This runs the four checks below in sequence and writes their outputs plus `run_record.json` (input SHA-256 hashes, row counts and violation counts). Exit codes: `0` no rule violations, `1` violations found (all outputs written), `2` missing CSV or invalid header, `3` output folder not empty, `4` a check failed. The full release needs about 4 GiB of free scratch space; set `TMPDIR` to a larger volume if needed.

**Option B: the same checks in Docker.**

| Check | Command | Output |
| --- | --- | --- |
| Source profile: keys, replays, conflicting versions, manifest membership | `bash validation/run_validation.sh data/full_F q1-output/profile-full_F` | `validation_report.json`, `join_cardinality.csv` |
| Reference linkage at C1 and C2 | see below (image `bdcc-q1-linkage`, default command) | `cutoff_linkage.csv` |
| Delivery counts vs manifest, one capture conflict | same image, `delivery_quality.py` | `delivery_counts.csv`, `capture_conflict.csv` |
| Source rules for D at both cutoffs | same image, `data_quality.py` | `data_quality_checks.csv` |

```bash
docker build -f validation/Dockerfile.linkage -t bdcc-q1-linkage validation
mkdir -p q1-output/linkage-full_F
linkage() {
  docker run --rm --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,size=4g,mode=1777 \
    --mount "type=bind,source=$PWD/data/full_F,target=/input,readonly" \
    --mount "type=bind,source=$PWD/q1-output/linkage-full_F,target=/output" "$@"
}
linkage bdcc-q1-linkage
linkage --entrypoint python bdcc-q1-linkage /app/delivery_quality.py
linkage --entrypoint python bdcc-q1-linkage /app/data_quality.py \
  --day 2026-01-31 --c1 2026-02-01T08:00:00Z --c2 2026-02-02T08:00:00Z
```

**Join diagnostics used for the exclusion and namespace evidence** (Python and DuckDB):

```bash
python validation/join_namespace.py data/full_F q1-output/namespace_join.csv
python validation/campaign_exclusion.py data/full_F q1-output/campaign_join.csv
```

The committed outputs are in [`docs/evidence/development_F/`](docs/evidence/development_F/) and [`docs/evidence/full_F/`](docs/evidence/full_F/), and the [validation run log](docs/evidence/RUN_LOG.md) records the Docker runs. These checks define the rules the Databricks pipeline applies: scoped keys, replays counted once, conflicting versions quarantined, delivery and effective time checked at each cutoff, and campaigns and tickets excluded from the financial joins.

## Databricks pipeline

Open the repository as a Git folder on `main` in Databricks Free Edition and use serverless compute. Create the schema `workspace.bdcc_f` and its `raw` Volume if needed. Put the CSVs in separate `development_F` and `full_F` folders.

| Order | Notebook | What it does |
| --- | --- | --- |
| 1 | [`00_setup`](notebooks/00_setup.py) | Loads the selected `dataset` into bronze tables. Use `development_F` or `full_F`. |
| 2 | [`02_reconciliation`](notebooks/02_reconciliation.py) | Builds the payment-level reconciliation and the intermediate daily totals. Use `dataset_tag = dev` or `full`, leave `output_prefix` empty and run once for each `cutoff_name`, C1 and C2. |
| 3 | [`02_tests`](notebooks/02_tests.ipynb) and [`02_trace`](notebooks/02_trace.ipynb) | Check the selected dataset and trace a payment back to the source records. Validation queries should return zero error rows. Use `full` and `payment_key = GW06|000474726` in the trace notebook to reproduce the report example. |
| 4 | [`03_exceptions_and_signoff`](notebooks/03_exceptions_and_signoff.ipynb) | Uses the same `dataset_tag` to build the exception queue and the final daily close with the sign-off decision. |
| 5 | [`04_benchmark`](notebooks/04_benchmark.ipynb) | Run with `dataset = full_F` after Q2 and Q3. Compares storage layouts for the daily close and recomputation with a saved snapshot for the seven-day query. Section 7 shows individual timings and medians. Do not run other heavy work at the same time, as it distorts the timings. |

For the report, use `payment_day = 2026-01-31` and `window_start = 2026-01-25` where those widgets are available. The final Delta tables in `workspace.bdcc_f` are `<tag>_reconciliation`, `<tag>_exception_queue` and `<tag>_daily_close_final`. The table `<tag>_daily_close` contains the intermediate Q2 totals.

## Q5 recovery job

Use the [Job definition](jobs/q5_recovery_job.json) after running the pipeline through Q3 for the selected dataset. Replace `REPO_PATH` with the Databricks Git folder path (for example `/Workspace/Users/<email>/BDCC_Project`), then create the Job from the JSON in the Jobs UI or with `databricks jobs create --json @jobs/q5_recovery_job.json`. The Job runs `02_reconciliation` (C1, then C2), `05_failure_point`, `03_exceptions_and_signoff` and `05_verify_recovery`; the two `05_` notebooks are Job tasks and are not run by hand. It writes only `q5_*` tables, never the `dev_*`/`full_*` tables. Keep the bronze inputs unchanged throughout the demonstration.

1. Run the clean Job with `output_prefix = clean_prefix = q5_clean` and `inject_failure = false`.
2. Run with `output_prefix = q5_recovery`, `clean_prefix = q5_clean`, `inject_failure = true` and a fresh `failure_token`. The Job stops after publishing C2 reconciliation.
3. Choose **Repair run** with the original parameters. Then start a new run with the same parameters as the failed run. In both cases, `verify` compares the outputs with the clean run.

The [recovery evidence index](docs/evidence/full_F/q5/README.md) lists the run records, screenshots and verification export.

## Evidence for the report

- **Q1** — [Source checks and join counts](docs/evidence/full_F/).
- **Q2** — [Bank and currency totals](docs/evidence/full_F/q2_daily_close_2026-01-31.csv), [expected amount breakdown](docs/evidence/full_F/q2_expected_components_2026-01-31.csv), [payment snapshots](docs/evidence/full_F/q2_payment_trace_GW06_000474726.csv) and [raw source references](docs/evidence/full_F/q2_payment_trace_GW06_000474726_sources.csv).
- **Q3** — [Sign-off by bank and currency](docs/evidence/full_F/q3_signoff_2026-01-31.csv) and [seven-day case counts by reason](docs/evidence/full_F/q3_window_trace_by_reason_c2.csv).
- **Q4** — [Benchmark timings and result checks](docs/evidence/full_F/q4/).
- **Q5** — [Recovery and rerun checks](docs/evidence/full_F/q5/recovery_evidence.csv).
