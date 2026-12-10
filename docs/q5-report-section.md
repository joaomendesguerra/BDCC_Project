## Q5. Can the bank recover a partial publication and reproduce both closes?

**Conclusion for the on-call engineer.** Yes. If the close Job fails after the C2 reconciliation commits and before the exception queue and the daily close final are published, use **Repair run** on the failed run: no parameter changes and nothing is deleted. The repaired outputs match a clean run exactly, with no duplicates, and a full rerun with the same parameters gives the same result. C1 never changes. Full release, D = 2026-01-31: clean run 730562776275369, failed and repaired run 962048288203774 (repair 727722122090404), rerun 263504759324208.

**Job and failure.** A serverless Job runs five tasks in series: `recon_c1` and `recon_c2` (`02_reconciliation`, one per cutoff), `failure_point` (checkpoint), `exceptions_signoff` (`03_exceptions_and_signoff`) and `verify`. Every input is a job parameter. The bronze tables in `workspace.bdcc_f` are only read, and the Job writes only tables named `q5_*` in that schema, never the group's `full_*` tables. With `inject_failure = true`, `failure_point` records the partial state and raises once. At that point `q5_recovery_full_reconciliation` already held the new C2 rows (998,320 rows, Delta version 1), and the exception queue and daily close final did not exist yet. A marker row in `q5_failure_markers` lets the Repair and later runs with the same parameters pass. The [task-level run record](evidence/full_F/q5/run_summary.csv) shows `failure_point` FAILED in the original attempt, with `exceptions_signoff` and `verify` not run, and all three SUCCESS in the repair of the same run. [Failed run graph](evidence/full_F/q5/run2_failed_graph.png) · [Checkpoint](evidence/full_F/q5/run2_failure_point_output.png)

**Table 1. Clean vs repaired vs rerun, Group F full release (D = 2026-01-31)**

| Output | Cutoff | Rows clean | Rows repaired | Rows rerun | Duplicate keys (repair / rerun) | EXCEPT ALL clean→out / out→clean (repair) | EXCEPT ALL (rerun) | Hash equal to clean |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `<prefix>_full_reconciliation` | C1 | 1,003,447 | 1,003,447 | 1,003,447 | 0 / 0 | 0 / 0 | 0 / 0 | yes |
| `<prefix>_full_reconciliation` | C2 | 998,320 | 998,320 | 998,320 | 0 / 0 | 0 / 0 | 0 / 0 | yes |
| `<prefix>_full_exception_queue` | C1 | 47,739 | 47,739 | 47,739 | 0 / 0 | 0 / 0 | 0 / 0 | yes |
| `<prefix>_full_exception_queue` | C2 | 110,529 | 110,529 | 110,529 | 0 / 0 | 0 / 0 | 0 / 0 | yes |
| `<prefix>_full_daily_close_final` | C1 | 9 | 9 | 9 | 0 / 0 | 0 / 0 | 0 / 0 | yes |
| `<prefix>_full_daily_close_final` | C2 | 9 | 9 | 9 | 0 / 0 | 0 / 0 | 0 / 0 | yes |

`<prefix>` is `q5_clean` in the clean run and `q5_recovery` in the failed, repaired and rerun Job, all in `workspace.bdcc_f`. Exact agreement means zero rows in both `EXCEPT ALL` directions, equal counts and equal hashes. The hash is the sum of `xxhash64` over all columns, so it ignores row order and changes if a row is duplicated. No column was excluded. The clean run reproduces the Q3 sign-off (18 closes for D, 31,115 blocking cases at C2), and all seven bronze tables stayed at Delta version 0 in every run. [Recovery evidence](evidence/full_F/q5/recovery_evidence.csv)

**Why recovery is safe.** Nothing is appended to an output. Each `02_reconciliation` task overwrites only its own cutoff and window (`replaceWhere`), so the C2 task never touches C1. The exception queue and the daily close final are rebuilt with `CREATE OR REPLACE`. A re-executed task replaces the rows it owns, and C1 rebuilt from unchanged inputs is identical.

**Table 2. C1 snapshot hash by stage** (`<prefix>` as in Table 1)

| Output | Failure checkpoint | After repair | After rerun | Clean |
| --- | --- | --- | --- | --- |
| `<prefix>_full_reconciliation` | -870106729340644478877 | -870106729340644478877 | -870106729340644478877 | -870106729340644478877 |
| `<prefix>_full_exception_queue` | not yet published | -2136648666708595613754 | -2136648666708595613754 | -2136648666708595613754 |
| `<prefix>_full_daily_close_final` | not yet published | 10974126248340763654 | 10974126248340763654 | 10974126248340763654 |

**Operating rule.** If the Job stops after a partial publication, repair the run; do not delete or edit outputs by hand. `verify` fails the Job unless the outputs match the clean reference, so a successful repaired run means the close can be republished. [Repaired run](evidence/full_F/q5/run2_repaired_graph.png) · [Rerun](evidence/full_F/q5/run3_rerun_graph.png)
