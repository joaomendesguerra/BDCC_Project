# BDCC Project — Group F

Payment reconciliation close for release F (payment day D = 2026-01-31, cutoffs C1 = 2026-02-01 08:00 UTC and C2 = 2026-02-02 08:00 UTC, investigation window 25–31 January 2026). MSc in Data Science and Advanced Analytics, NOVA IMS.

## Group members

| Name | Student number |
| --- | --- |
| João Guerra | 20260652 |
| Diogo Dias | 20260507 |
| Laura Estevens | 20260514 |
| Filipa Balasteiro | 20260667 |
| Pedro Correia | 20260638 |
| Marta Rosas | 20260651 |

## Answers and documentation

| Question | Documentation | Code |
| --- | --- | --- |
| Q1. Which sources and keys can Finance trust? | [`docs/q1.md`](docs/q1.md) | [`validation/`](validation/) (Docker) |
| Q2. How much should have settled, and how much did? | [`docs/q2.md`](docs/q2.md) | `notebooks/00_setup`, `02_reconciliation`, `02_tests`, `02_trace` |
| Q3. Which cases require action, and can Finance sign off? | [`docs/q3.md`](docs/q3.md) | `notebooks/03_exceptions_and_signoff` |
| Q4. Which design performs best for the two workloads? | [`docs/q4.md`](docs/q4.md) | `notebooks/04_benchmark` |
| Q5. Can the bank recover a partial publication? | [`docs/q5.md`](docs/q5.md) | [`jobs/q5_recovery_job.json`](jobs/q5_recovery_job.json), `notebooks/05_*` |

The three required outputs are Delta tables in `workspace.bdcc_f`, one set per dataset (`dev_*` for `development_F`, `full_*` for `full_F`), with both cutoffs in the same table:

| Output | Table | Grain |
| --- | --- | --- |
| Reconciliation | `<tag>_reconciliation` | One row per cutoff, payment key and currency |
| Exception queue | `<tag>_exception_queue` | One case per cutoff, payment key, currency and reason |
| Daily close | `<tag>_daily_close_final` | One row per cutoff, payment day, bank and currency, with `blocking_case_count` and `sign_off_decision` |

`<tag>_daily_close` is the intermediate Q2 aggregate that `daily_close_final` is built from. Amounts are integer minor units and currencies are never mixed in a row.

## Repository structure

| Location | Contents |
| --- | --- |
| [`notebooks/`](notebooks/) | Databricks notebooks for Q2–Q5 (`.py` source and `.ipynb`, run from a Databricks Git folder) |
| [`jobs/`](jobs/) | Q5 multi-task Job definition |
| [`validation/`](validation/) | Q1 Dockerfiles, validators and run script |
| [`docs/`](docs/) | One document per question (`q1.md`–`q5.md`) and report sections |
| [`docs/evidence/`](docs/evidence/) | Committed evidence for `development_F` and `full_F` (Q1 validation, Q2 totals and trace, Q3 sign-off and window trace, Q4 timings, Q5 recovery runs) |
| [`tests/`](tests/) | Local test fixtures |
| [`data/`](data/) | Data dictionary, development archive and local download location for the full archive |

Git ignores the downloaded full archive and extracted CSV directories in `data/`, as well as local validation runs in `q1-output/`.

## Combined Q1 validation

With Python 3.12 and DuckDB installed, run the existing Group F checks in sequence:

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

The validator mounts the input read-only and writes `validation_report.json` and `join_cardinality.csv` to the specified output directory. It uses temporary on-disk SQLite storage and keeps identifiers as text. See [Q1 findings](docs/q1.md) for the source roles, key definitions and interpretation.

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

## Databricks pipeline (Q2–Q4)

Environment: Databricks Free Edition, serverless general compute, catalog `workspace`, schema `bdcc_f`. Clone this repository as a Databricks Git folder and run the notebooks from it.

1. **Data.** Create the schema `workspace.bdcc_f` and the Volume `workspace.bdcc_f.raw`, then upload the nine CSV files of each release to `/Volumes/workspace/bdcc_f/raw/development_F/` and `/Volumes/workspace/bdcc_f/raw/full_F/`.
2. **Bronze tables.** Run `notebooks/00_setup` with `dataset = development_F`, then with `dataset = full_F`. It loads the seven sources used by the close as STRING columns into `<tag>_<source>`, prints all seven row counts and checks the counts of `gateway_requests` and `processor_events` against Q1.
3. **Reconciliation (Q2).** Run `notebooks/02_reconciliation` twice per dataset, with `dataset_tag = dev|full`, `payment_day = 2026-01-31`, `window_start = 2026-01-25` and `cutoff_name = C1`, then `C2`. Leave `output_prefix` empty. Each run replaces only its own cutoff and window (`replaceWhere`), so reruns do not duplicate rows and C2 never overwrites C1. Run `02_tests` with the same `dataset_tag` (the default is `full`). Each validation query should return zero rows. Run `02_trace` with `dataset_tag = full` to reproduce the payment trace in the report.
4. **Exceptions and sign-off (Q3).** Run `notebooks/03_exceptions_and_signoff` with the same `dataset_tag` and `payment_day`. It writes `<tag>_exception_queue` and `<tag>_daily_close_final` and stops if any of the tests E1–E3 or S1 fails.
5. **Benchmark (Q4).** Run `notebooks/04_benchmark` with `dataset = full_F` after steps 2–4 for `full`, since it uses the Q2/Q3 tables as read-only references. It writes Parquet copies to the Volume `workspace.bdcc_f.q4`, the snapshot `q4_full_recon_c2_snapshot` and appends every timed run to `q4_full_timings`. Do not run other heavy work at the same time, because it distorts the timings.
6. **Recovery (Q5).** Create and run the Job as described below. It writes only `q5_*` tables and never the `dev_*`/`full_*` tables.

Notebook parameters are Databricks widgets (Parameters panel). Changing a widget re-runs only the cells that read it, so run the whole notebook after changing a parameter.

## Q5 recovery job

The Databricks Job is defined in [`jobs/q5_recovery_job.json`](jobs/q5_recovery_job.json). Replace the five occurrences of `REPO_PATH` with the path of the workspace Git folder, for example `/Workspace/Users/<email>/BDCC_Project`, then create the Job from the JSON in the UI or with the CLI:

```bash
databricks jobs create --json @jobs/q5_recovery_job.json
```

The Job reads the bronze tables in `workspace.bdcc_f` and writes only tables named `workspace.bdcc_f.q5_<clean|recovery>_<tag>_*`. Run the clean run first, then the run with the injected failure, its Repair run and the rerun, first with `dataset_tag = dev` and then with `full`. [`docs/q5.md`](docs/q5.md) gives the parameters of each run and the Repair steps. A Repair through the CLI must send the original run's `job_parameters`.

The full-release evidence is in [`docs/evidence/full_F/q5/`](docs/evidence/full_F/q5/): the recovery evidence table, a task-level run summary and the `get-run` records. The report section is [`docs/q5-report-section.md`](docs/q5-report-section.md).
