# Q5 evidence: full release

Files produced by the Q5 recovery Job (`jobs/q5_recovery_job.json`, Job 660379266044948) for `dataset_tag = full` and D = 2026-01-31. Follow the runbook in `docs/q5.md`.

| Run | job_run_id |
| --- | --- |
| Run 1, clean | 730562776275369 |
| Run 2, failed and repaired | 962048288203774 (repair 727722122090404) |
| Run 3, rerun | 263504759324208 |

## Run records (Databricks CLI)

These files are the primary record of the runs. The screenshots below complement them; they do not replace them.

In the `runs/*.json` files the user's email (run owner and workspace paths) is replaced by `<user>`. Nothing else was changed.

| File | Content | How it was produced |
| --- | --- | --- |
| `recovery_evidence.csv` | Every row of `workspace.bdcc_f.q5_clean_full_recovery_evidence` and `workspace.bdcc_f.q5_recovery_full_recovery_evidence` (118 rows) | Export query in `docs/q5.md`, section 5 |
| `run_summary.csv` | One row per task and attempt: run, `run_id`, `repair_id` (empty for the original attempt), `task_key`, attempt, `task_run_id`, state, result state, start and end (UTC). Shows `failure_point` FAILED in the original attempt of Run 2, `exceptions_signoff` and `verify` SKIPPED (`UPSTREAM_FAILED`) in that attempt, and all three SUCCESS in repair 727722122090404 | Built from the `runs/*.json` files |
| `runs/run1_clean.json` | `databricks jobs get-run 730562776275369 --include-history` | CLI, read-only |
| `runs/run2_failed_repaired.json` | `databricks jobs get-run 962048288203774 --include-history`, with the repair history | CLI, read-only |
| `runs/run3_rerun.json` | `databricks jobs get-run 263504759324208 --include-history` | CLI, read-only |
| `runs/run2_failure_point_error.json` | `databricks jobs get-run-output 875484370386621`: `RuntimeError: Injected failure after C2 reconciliation commit` and its trace | CLI, read-only |

## Screenshots

| File | Content | How to produce it |
| --- | --- | --- |
| `run2_failed_graph.png` | Run 2 graph, original attempt: `recon_c1`, `recon_c2` Succeeded, `failure_point` Failed, `exceptions_signoff` and `verify` not run | Screenshot of the run page |
| `run2_failure_point_output.png` | `failure_point` output: the injected error and the checkpoint table | Screenshot of the task output |
| `run2_repaired_graph.png` | Run 2 after Repair run: all tasks Succeeded, same run id | Screenshot of the run page |
| `run2_repair_verify.png` | `verify` result table with stage `after_repair` | Screenshot of the task output |
| `run3_rerun_graph.png` | Run 3 graph: all tasks Succeeded | Screenshot of the run page |
| `run3_rerun_verify.png` | `verify` result table with stage `after_rerun` | Screenshot of the task output |
| `run1_clean_verify.png` (optional) | `verify` output of the clean run with "Clean run matches docs/q3.md." | Screenshot of the task output |

The run ids, task run ids, UTC start and end times and task states of the dev and full cycles are also in the run table of `docs/q5.md`. The dev cycle was run first and passed; its evidence stays in `workspace.bdcc_f.q5_*_dev_recovery_evidence` and was not exported.
