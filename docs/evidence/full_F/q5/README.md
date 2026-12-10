# Q5 evidence: full release

Files produced by the Q5 recovery Job (`jobs/q5_recovery_job.json`). Follow the runbook in `docs/q5.md`. The development cycle goes in `docs/evidence/development_F/q5/` with the same file names.

| File | Content | How to produce it |
| --- | --- | --- |
| `recovery_evidence.csv` | Every row of `workspace.bdcc_f.q5_clean_full_recovery_evidence` and `workspace.bdcc_f.q5_recovery_full_recovery_evidence` (dev: `q5_clean_dev_…` and `q5_recovery_dev_…`) | Export query in `docs/q5.md`, section 5 |
| `run2_failed_graph.png` | Run 2 graph: `recon_c1`, `recon_c2` Succeeded, `failure_point` Failed, `exceptions_signoff` and `verify` not run | Screenshot of the run page |
| `run2_failure_point_output.png` | `failure_point` output: the injected error and the checkpoint table | Screenshot of the task output |
| `run2_repaired_graph.png` | Run 2 after Repair run: all tasks Succeeded, same run id | Screenshot of the run page |
| `run2_repair_verify.png` | `verify` result table with stage `after_repair` | Screenshot of the task output |
| `run3_rerun_graph.png` | Run 3 graph: all tasks Succeeded | Screenshot of the run page |
| `run3_rerun_verify.png` | `verify` result table with stage `after_rerun` | Screenshot of the task output |
| `run1_clean_verify.png` (optional) | `verify` output of the clean run with "Clean run matches docs/q3.md." | Screenshot of the task output |

Record the run ids, task run ids, UTC start and end times and task states in the run table of `docs/q5.md`.
