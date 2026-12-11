# BDCC Project Guide

Group F, MSc in Data Science and Advanced Analytics, NOVA IMS. The target payment day is 31 January 2026. C1 is 1 February at 08:00 UTC and C2 is 2 February at 08:00 UTC. The investigation window covers 25–31 January.

[Validate the inputs](#combined-q1-validation) · [Run the Databricks pipeline](#databricks-pipeline-q2q4) · [Reproduce the recovery](#q5-recovery-job) · [Find the evidence](#evidence)

## Group members

| Name | Student number |
| --- | --- |
| João Guerra | 20260652 |
| Diogo Dias | 20260507 |
| Laura Estevens | 20260514 |
| Filipa Balasteiro | 20260667 |
| Pedro Correia | 20260638 |
| Marta Rosas | 20260651 |

## Combined Q1 validation

Use Python 3.12 for the combined validator or Docker for the container checks below. See the [dataset notes and data dictionary](data/README.md) for Group F inputs.

```bash
python -m pip install duckdb==1.4.4
unzip -n data/development_F.zip 'development_F/*.csv' -d data
python validation/run_all.py data/development_F q1-output/development-run
```

Place the extracted Group F CSV files supplied through the course in `data/full_F/`. Use a separate empty output directory for each run. The submitted code works with a Moodle ZIP or GitHub source archive. The run record uses the checkout SHA when Git metadata is available, then `GIT_COMMIT` if supplied, and otherwise records `unknown`.

The full-release SQLite profiler needs several gigabytes of scratch space. Allow at least 4 GiB free for scratch in addition to the extracted input files and output directory. For a native run, choose a writable temporary directory on a volume with enough space and set `TMPDIR`:

```bash
mkdir -p /path/to/large-volume/bdcc-scratch
df -h /path/to/large-volume/bdcc-scratch
TMPDIR=/path/to/large-volume/bdcc-scratch python validation/run_all.py data/full_F q1-output/full-run
```

The remaining checks use DuckDB.

| Exit code | Meaning |
| --- | --- |
| `0` | Completed with no rule violations |
| `1` | Completed with rule violations. All outputs are available. |
| `2` | A required CSV is missing or has an invalid header |
| `3` | The output directory is non-empty or a run already holds it |
| `4` | A check or the runner failed before validation completed |

`run_record.json` records the run name, status, UTC time, Git commit, per-source row counts, per-check violation counts and streaming SHA-256 hashes of the CSV inputs. An input-error record lists the missing or invalid inputs and hashes for files that were present. Failed checks print a diagnostic. Use a fresh output location after a partial run.

## Q1 source validation

The Docker script runs the source profiler. Use the combined Python command above to generate the full set of outputs. With Docker running, extract the development data and run the profiler:

```bash
unzip -n data/development_F.zip 'development_F/*.csv' -d data
bash validation/run_validation.sh data/development_F q1-output/development_F
```

For the full release, use the course CSV files placed in `data/full_F/`:

```bash
bash validation/run_validation.sh data/full_F q1-output/full_F
```

Allow sufficient space in Docker's storage for the profiler's temporary files.

The validator mounts the input read-only and writes `validation_report.json` and `join_cardinality.csv` to the specified output directory. It uses temporary on-disk SQLite storage and keeps identifiers as text. The source profiles and join counts are in the [development evidence](docs/evidence/development_F/) and [full-release evidence](docs/evidence/full_F/).

### Reference linkage at C1 and C2

With the full CSV files extracted to `data/full_F/`, run the cutoff linkage check:

```bash
mkdir -p q1-output/linkage-full
docker build -f validation/Dockerfile.linkage -t bdcc-q1-linkage validation
docker run --rm --user "$(id -u):$(id -g)" \
  --mount "type=bind,source=$PWD/data/full_F,target=/input,readonly" \
  --mount "type=bind,source=$PWD/q1-output/linkage-full,target=/output" \
  bdcc-q1-linkage
```

The output is `q1-output/linkage-full/cutoff_linkage.csv`. Substitute the development input and a separate output directory to reproduce the development evidence.

### Delivery completeness and capture conflicts

Use the same Docker image to compare observed and declared row counts for each source delivery and extract one traceable C2 capture conflict:

```bash
mkdir -p q1-output/quality-full
docker run --rm --user "$(id -u):$(id -g)" \
  --mount "type=bind,source=$PWD/data/full_F,target=/input,readonly" \
  --mount "type=bind,source=$PWD/q1-output/quality-full,target=/output" \
  --entrypoint python bdcc-q1-linkage /app/delivery_quality.py
```

The output files are `delivery_counts.csv` and `capture_conflict.csv`. Delivery counts use raw rows, including replays. The conflict extract may be empty if the input has no qualifying capture conflict.

### Source rule checks by payment day

Build the linkage image as above, then run the rule checks with the payment day and both UTC cutoffs supplied explicitly:

```bash
mkdir -p q1-output/dq-full_F
docker run --rm --user "$(id -u):$(id -g)" --tmpfs /tmp:rw,size=4g,mode=1777 \
  --mount "type=bind,source=$PWD/data/full_F,target=/input,readonly" \
  --mount "type=bind,source=$PWD/q1-output/dq-full_F,target=/output" \
  --entrypoint python bdcc-q1-linkage /app/data_quality.py \
  --day 2026-01-31 --c1 2026-02-01T08:00:00Z --c2 2026-02-02T08:00:00Z
```

The output is `data_quality_checks.csv`. The temporary mount provides scratch space for DuckDB in the validation container. Each count is scoped to the raw extract or to the specified payment day at a cutoff. To reproduce the development evidence, substitute `data/development_F` and use a separate output directory.

### Settlement namespace and campaign joins

With DuckDB installed, run the two diagnostics separately from the combined validator:

```bash
python validation/join_namespace.py data/full_F q1-output/namespace_join.csv
python validation/campaign_exclusion.py data/full_F q1-output/campaign_join.csv
```

## Databricks pipeline (Q2–Q4)

Environment: Databricks Free Edition, serverless general compute, catalog `workspace`, schema `bdcc_f`. Clone this repository as a Databricks Git folder, select `main` and pull before running the notebooks.

1. **Data.** Create the schema `workspace.bdcc_f` and the Volume `workspace.bdcc_f.raw`, then upload the nine CSV files of each release to `/Volumes/workspace/bdcc_f/raw/development_F/` and `/Volumes/workspace/bdcc_f/raw/full_F/`.
2. **Bronze tables.** Run `notebooks/00_setup` with `dataset = development_F`, then with `dataset = full_F`. It loads the seven sources used by the close as STRING columns into `<tag>_<source>`, prints all seven row counts and checks the counts of `gateway_requests` and `processor_events` against Q1.
3. **Reconciliation (Q2).** Run `notebooks/02_reconciliation` twice per dataset, with `dataset_tag = dev|full`, `payment_day = 2026-01-31`, `window_start = 2026-01-25` and `cutoff_name = C1`, then `C2`. Leave `output_prefix` empty. Each run replaces only its own cutoff and window (`replaceWhere`), so reruns do not duplicate rows and C2 never overwrites C1. Run `02_tests` with the same `dataset_tag` (the default is `full`). Each validation query should return zero rows. Run `02_trace` with `dataset_tag = full` to reproduce the payment trace in the report.
4. **Exceptions and sign-off (Q3).** Run `notebooks/03_exceptions_and_signoff` with the same `dataset_tag` and `payment_day`. It writes `<tag>_exception_queue` and `<tag>_daily_close_final` and stops if any of the tests E1–E3 or S1 fails.
5. **Benchmark (Q4).** Run `notebooks/04_benchmark` with `dataset = full_F` after steps 2–4 for `full`, since it uses the Q2/Q3 tables as read-only references. It writes Parquet copies to the Volume `workspace.bdcc_f.q4`, the snapshot `q4_full_recon_c2_snapshot` and appends every timed run to `q4_full_timings`. Do not run other heavy work at the same time, because it distorts the timings.
6. **Recovery (Q5).** Create and run the Job as described below. It writes only `q5_*` tables and never the `dev_*`/`full_*` tables.

After changing a widget in the Parameters panel, run the whole notebook with the new values. The Q2 cutoff timestamp is derived from `payment_day` and `cutoff_name`. Reporting dates with overlapping windows can replace rows for the shared days under the same cutoff name.

### Output tables

The three required outputs are Delta tables in `workspace.bdcc_f`, one set per dataset (`dev_*` for `development_F`, `full_*` for `full_F`), with both cutoffs in the same table:

| Output | Table | Grain |
| --- | --- | --- |
| Reconciliation | `<tag>_reconciliation` | One row per cutoff, payment key and currency |
| Exception queue | `<tag>_exception_queue` | One case per cutoff, payment key, currency and reason |
| Daily close | `<tag>_daily_close_final` | One row per cutoff, payment day, bank and currency, with `blocking_case_count` and `sign_off_decision` |

`<tag>_daily_close` is the intermediate Q2 aggregate that `daily_close_final` is built from. Amounts are integer minor units and currencies are never mixed in a row.

### Benchmark checks (Q4)

Use both Q2 and Q3 outputs from the full release as the reference. The notebook runs one warm-up followed by three timed requests per configuration and checks the results against the reference after each request. The daily close uses three layouts. The seven-day query compares recomputation from plain Parquet with a materialised C2 Delta snapshot. The snapshot build has its own timing.

In notebook section 7, `summary` gives the median, range and warm-up per configuration. `runs` gives individual measurements from the current session. Section 7.1 reads the history in `q4_full_timings`. A shared `run_started` value identifies each session. Round 0 records the W2 warm-ups and snapshot build separately from the timed requests. See the [benchmark evidence and export queries](docs/evidence/full_F/q4/).

## Q5 recovery job

Run the Databricks pipeline through Q3 for the selected dataset before starting Q5. The Job reads the bronze tables and the Q3 notebook's opening cells also read the ordinary Q2 tables. Keep the bronze tables unchanged across the clean run, failure, repair and rerun. Run the demonstration on `dev` first and then on `full`. Run the full demonstration separately from the Q4 benchmark.

### Create the Job

Use the Git folder on `main`. Copy the [Job definition](jobs/q5_recovery_job.json) and replace all five occurrences of `REPO_PATH` with that folder's workspace path, for example `/Workspace/Users/<email>/BDCC_Project`. Save the copy as `q5_recovery_job.local.json`. Create the Job from that file in Jobs & Pipelines or run `databricks jobs create --json @q5_recovery_job.local.json` with an authenticated CLI.

For a manual setup, use serverless notebook tasks and make each task depend on the one above it.

| Task | Notebook | Task parameters |
| --- | --- | --- |
| `recon_c1` | `02_reconciliation` | `cutoff_name = C1` |
| `recon_c2` | `02_reconciliation` | `cutoff_name = C2` |
| `failure_point` | `05_failure_point` | `job_run_id = {{job.run_id}}`, `task_run_id = {{task.run_id}}` |
| `exceptions_signoff` | `03_exceptions_and_signoff` | |
| `verify` | `05_verify_recovery` | `job_run_id = {{job.run_id}}`, `task_run_id = {{task.run_id}}` |

Use the seven Job parameters from the JSON. Set maximum concurrent runs to one and retries to zero per task. Disable serverless auto-optimization so an automatic retry cannot hide the injected failure.

### Run, repair and rerun

Use the same `dataset_tag` throughout each cycle, with `payment_day = 2026-01-31`, `window_start = 2026-01-25` and `clean_prefix = q5_clean`. Use a fresh `failure_token` for each demonstration, then keep it throughout the cycle.

| Step | `output_prefix` | `inject_failure` | What to check |
| --- | --- | --- | --- |
| Clean run | `q5_clean` | `false` | All five tasks succeed and `verify` records `clean_reference`. |
| Injected failure | `q5_recovery` | `true` | Both reconciliation tasks succeed. `failure_point` fails after committing C2 reconciliation. The two downstream tasks are skipped. |
| Repair | `q5_recovery` | `true` | Open the failed run and select **Repair run** with the original parameters. The failed task and the two downstream tasks rerun under the same Job run ID. `verify` records `after_repair`. |
| Rerun | `q5_recovery` | `true` | Start a new run with the same parameters as the failed run. All five tasks succeed and `verify` records `after_rerun`. |

For a CLI repair, send the original `job_parameters` explicitly. Include `latest_repair_id` if the run has already been repaired. Inspect the failed task output if a check fails, then repair the same run after fixing the cause.

After repair and rerun, check `duplicate_keys`, `missing_vs_reference` and `extra_vs_reference` in the verification output. All three values must be zero for each output and cutoff. Compare the C1 checkpoint hash for any output that existed at failure time. If an output first appears after repair, compare it with the clean run.

The [Q5 evidence index](docs/evidence/full_F/q5/README.md) lists the exported run records and screenshots. To export both evidence tables for `full`, use the query below.

```sql
SELECT * FROM workspace.bdcc_f.q5_clean_full_recovery_evidence
UNION ALL
SELECT * FROM workspace.bdcc_f.q5_recovery_full_recovery_evidence
ORDER BY evidence_ts, stage, check_name, table_name, cutoff_name;
```

## Evidence

| Question | Where to check |
| --- | --- |
| Q1 | [Input hashes, validation reports and join counts](docs/evidence/) |
| Q2 | [Daily close](docs/evidence/full_F/q2_daily_close_2026-01-31.csv), [payment snapshots](docs/evidence/full_F/q2_payment_trace_GW06_000474726.csv), [trace source rows](docs/evidence/full_F/q2_payment_trace_GW06_000474726_sources.csv) and [expected amount breakdown](docs/evidence/full_F/q2_expected_components_2026-01-31.csv) with its [SQL query](docs/evidence/full_F/q2_expected_components.sql) |
| Q3 | [Sign-off by bank and currency](docs/evidence/full_F/q3_signoff_2026-01-31.csv), [queue checks](docs/evidence/full_F/q3_queue_checks.csv), [seven-day totals by reason](docs/evidence/full_F/q3_window_trace_by_reason_c2.csv) and section Q3.2 of the [notebook](notebooks/03_exceptions_and_signoff.ipynb) for cutoff transitions and source examples |
| Q4 | [Timings and result checks](docs/evidence/full_F/q4/), including the [11 December session](docs/evidence/full_F/q4/q4_summary_session_2026-12-11T165722.csv) |
| Q5 | [Run records, repair checks and screenshots](docs/evidence/full_F/q5/README.md) |
