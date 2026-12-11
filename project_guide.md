# BDCC Project Guide

Group F · Payment reconciliation · NOVA IMS

The project reconstructs the close for 31 January 2026 at two cutoffs. C1 is 1 February at 08:00 UTC and C2 is 2 February at 08:00 UTC. The investigation window covers 25–31 January. The accompanying report explains the decisions and results.

## Repository layout

| Location | Contents |
| --- | --- |
| [`data/`](data/) | Data dictionary and development extract. The full release is supplied separately. |
| [`validation/`](validation/) | Dockerfiles and source validation for Q1. |
| [`notebooks/`](notebooks/) | Databricks pipeline, checks, payment trace and benchmark. |
| [`jobs/`](jobs/) | Databricks Job definition for the Q5 recovery demonstration. |
| [`docs/evidence/`](docs/evidence/) | Validation outputs, close and trace exports, benchmark timings and recovery records. |

## Q1 source validation

Run the Docker profiler from the repository root with the extracted Group F CSVs. The command below uses the full release in `data/full_F`.

```bash
bash validation/run_validation.sh data/full_F q1-output/full_F
```

The profiler writes `validation_report.json` and `join_cardinality.csv`. The two Dockerfiles and the [validation run log](docs/evidence/RUN_LOG.md) show how the source checks were run. The [development](docs/evidence/development_F/) and [full-release](docs/evidence/full_F/) outputs include the linkage, delivery and data-quality checks.

## Databricks pipeline

Open the repository as a Git folder on `main` in Databricks Free Edition and use serverless compute. Create the schema `workspace.bdcc_f` and its `raw` Volume if needed. Put the CSVs in separate `development_F` and `full_F` folders.

| Order | Notebook | What it does |
| --- | --- | --- |
| 1 | [`00_setup`](notebooks/00_setup.py) | Loads the selected `dataset` into bronze tables. Use `development_F` or `full_F`. |
| 2 | [`02_reconciliation`](notebooks/02_reconciliation.py) | Builds the payment-level reconciliation and the intermediate daily totals. Use `dataset_tag = dev` or `full`, leave `output_prefix` empty and run once for each `cutoff_name`, C1 and C2. |
| 3 | [`02_tests`](notebooks/02_tests.ipynb) and [`02_trace`](notebooks/02_trace.ipynb) | Check the selected dataset and trace a payment back to the source records. Validation queries should return zero error rows. Use `full` in the trace notebook to reproduce the report example. |
| 4 | [`03_exceptions_and_signoff`](notebooks/03_exceptions_and_signoff.ipynb) | Uses the same `dataset_tag` to build the exception queue and the final daily close with the sign-off decision. |
| 5 | [`04_benchmark`](notebooks/04_benchmark.ipynb) | Run with `dataset = full_F` after Q2 and Q3. Compares storage layouts for the daily close and recomputation with a saved snapshot for the seven-day query. Section 7 shows individual timings and medians. |

For the report, use `payment_day = 2026-01-31` and `window_start = 2026-01-25` where those widgets are available. The final Delta tables in `workspace.bdcc_f` are `<tag>_reconciliation`, `<tag>_exception_queue` and `<tag>_daily_close_final`. The table `<tag>_daily_close` contains the intermediate Q2 totals.

## Q5 recovery job

Use the [Job definition](jobs/q5_recovery_job.json) after running the pipeline through Q3 for the selected dataset. Replace `REPO_PATH` with the Databricks Git folder path. Keep the bronze inputs unchanged throughout the demonstration.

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
