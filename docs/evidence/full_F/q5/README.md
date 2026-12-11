# Q5 evidence: full release

Files produced by the Q5 recovery Job (`jobs/q5_recovery_job.json`, Job 660379266044948) for `dataset_tag = full` and D = 2026-01-31. Follow the [recovery runbook](../../../../project_guide.md#q5-recovery-job).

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
| `recovery_evidence.csv` | Every row of `workspace.bdcc_f.q5_clean_full_recovery_evidence` and `workspace.bdcc_f.q5_recovery_full_recovery_evidence` (118 rows) | Export query in the [recovery runbook](../../../../project_guide.md#q5-recovery-job) |
| `run_summary.csv` | One row per task and attempt: run, `run_id`, `repair_id` (empty for the original attempt), `task_key`, attempt, `task_run_id`, state, result state, start and end (UTC). Shows `failure_point` FAILED in the original attempt of Run 2, `exceptions_signoff` and `verify` SKIPPED (`UPSTREAM_FAILED`) in that attempt, and all three SUCCESS in repair 727722122090404 | Built from the `runs/*.json` files |
| `runs/run1_clean.json` | `databricks jobs get-run 730562776275369 --include-history` | CLI, read-only |
| `runs/run2_failed_repaired.json` | `databricks jobs get-run 962048288203774 --include-history`, with the repair history | CLI, read-only |
| `runs/run3_rerun.json` | `databricks jobs get-run 263504759324208 --include-history` | CLI, read-only |
| `runs/run2_failure_point_error.json` | `databricks jobs get-run-output 875484370386621`: `RuntimeError: Injected failure after C2 reconciliation commit` and its trace | CLI, read-only |

## Screenshots

Taken in the Databricks UI on 2026-12-10. Where a table was wider than the screen, the parts were captured at the same scroll position and joined side by side or one above the other.

| File | Content |
| --- | --- |
| `run2_failed_graph.png` | Run 2, Timeline view: `recon_c1` and `recon_c2` succeed, `failure_point` fails (red), `exceptions_signoff` and `verify` are Skipped, then the repair reruns the last three tasks and they succeed |
| `run2_failure_point_output.png` | `failure_point`, original attempt (task run 875484370386621): the checkpoint table (bronze tables at Delta version 0, `q5_recovery_full_reconciliation` at version 1 with the C1 and C2 rows, exception queue and daily close final not yet published) and, below it, the cell that writes the marker and raises `RuntimeError: Injected failure after C2 reconciliation commit` |
| `run2_repaired_graph.png` | Run 2 graph after the repair: all five tasks Succeeded, with 2 attempts for `failure_point`, `exceptions_signoff` and `verify` |
| `run2_repair_verify.png` | `verify` after the repair (task run 423685866575466): stage `after_repair`, row counts equal to the clean reference, `duplicate_keys`, `missing_vs_reference` and `extra_vs_reference` 0 for every `table_fingerprint` row, `passed = true` on all 16 rows shown |
| `run3_rerun_graph.png` | Run 3 graph: all five tasks Succeeded, one attempt each |
| `run3_rerun_verify.png` | `verify` of Run 3 (task run 622617386858275): the same table with stage `after_rerun`, all comparisons 0 and `passed = true` |

The `detail` column and the `table_history` rows are not in the screenshots; they are in `recovery_evidence.csv`. The `q3_sanity` row in `recovery_evidence.csv` records the clean run's comparison with the Q3 reference.

## Development run record

The development cycle ran before the full release. Its check results are in `workspace.bdcc_f.q5_*_dev_recovery_evidence`.

| Run | Dataset | job_run_id | failure_point task_run_id | verify task_run_id | Start (UTC) | End (UTC) | recon_c1 | recon_c2 | failure_point | exceptions_signoff | verify |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 clean | dev | 931701929169446 | 451660859105024 | 58204392793965 | 2026-12-10 18:41:07 | 18:44:39 | Succeeded | Succeeded | Succeeded | Succeeded | Succeeded |
| 2 failed | dev | 104590525352053 | 318593594287335 | 997984114121533 (not run) | 2026-12-10 18:45:01 | 18:46:44 | Succeeded | Succeeded | Failed | Upstream failed | Upstream failed |
| 2 repair (CLI, no parameters) | dev | (same as Run 2), repair 838214438606280 | 479513431506937 | 188437326637370 (not run) | 2026-12-10 18:47:02 | 18:47:22 | | | Failed (ran with the Job default `dataset_tag = full`, nothing written) | Upstream failed | Upstream failed |
| 2 repair | dev | (same as Run 2), repair 1100719756060568 | 905299159232464 | 563113865169434 | 2026-12-10 18:50:36 | 18:52:09 | | | Succeeded | Succeeded | Succeeded |
| 3 rerun | dev | 1103419017251852 | 583008078263373 | 253092709041503 | 2026-12-10 18:53:05 | 18:55:45 | Succeeded | Succeeded | Succeeded | Succeeded | Succeeded |
