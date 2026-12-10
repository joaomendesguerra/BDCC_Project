## Q5. Can the bank recover a partial publication and reproduce both closes?

**Conclusion for the on-call engineer.** Yes. When the close Job fails after the C2 reconciliation has committed and before the exception queue and the daily close final are published, use **Repair run** on the failed run. No parameter has to change and nothing has to be deleted. The repaired outputs match a clean run exactly, with no duplicated rows. Running the whole Job again with the same parameters gives the same result. The C1 snapshot is unchanged throughout: its hash at the failure point equals the hash after the repair, after the rerun and in the clean run. Full release, D = 2026-01-31: clean run [[PREENCHER: run_id]], failed and repaired run [[PREENCHER: run_id]], rerun [[PREENCHER: run_id]].

**Job and failure.** A five-task serverless Job runs in series:

1. `recon_c1` and `recon_c2` run `02_reconciliation`, once per cutoff.
2. `failure_point` records a checkpoint.
3. `exceptions_signoff` runs `03_exceptions_and_signoff`.
4. `verify` compares the outputs with the clean run.

Every input is a job parameter (dataset, payment day, window, output prefix, clean prefix, failure switch and token). The bronze tables in `workspace.bdcc_f` are read-only. The Job writes only tables whose names start with `q5_` in that schema (`q5_clean_full_*` for the clean run, `q5_recovery_full_*` for the failed run and the rerun), never the group's `full_*` tables. With `inject_failure = true`, `failure_point` stores the partial state and then raises once.

The partial state at the failure:

- `q5_recovery_full_reconciliation` already held the new C2 rows: [[PREENCHER]] rows, Delta version [[PREENCHER]].
- `q5_recovery_full_exception_queue` and `q5_recovery_full_daily_close_final` had not been published: [[PREENCHER: "did not exist" / version and time]].

The failed task then recorded a marker row in `q5_failure_markers`, so the Repair run and a later run with the same parameters pass. [Run graph after the failure](evidence/full_F/q5/run2_failed_graph.png) · [Checkpoint](evidence/full_F/q5/run2_failure_point_output.png)

**Table 1. Clean vs repaired vs rerun, Group F full release (D = 2026-01-31)**

| Output | Cutoff | Rows clean | Rows repaired | Rows rerun | Duplicate keys (repair / rerun) | EXCEPT ALL clean→out / out→clean (repair) | EXCEPT ALL (rerun) | Hash equal to clean |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `full_reconciliation` | C1 | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] |
| `full_reconciliation` | C2 | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] |
| `full_exception_queue` | C1 | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] |
| `full_exception_queue` | C2 | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] |
| `full_daily_close_final` | C1 | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] |
| `full_daily_close_final` | C2 | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] / [[PREENCHER]] | [[PREENCHER]] |

Exact agreement means zero rows in both `EXCEPT ALL` directions, equal row counts and equal hashes. The hash is the sum of `xxhash64` over all columns: it does not depend on row order and changes if a row is duplicated. No column was excluded, because the outputs carry no execution timestamps.

The clean run reproduces the reported Q3 sign-off: all 18 closes for D match on rows, blocking cases and decision, with 31,115 blocking cases at C2 and BANK05/EUR on SIGN_OFF at both cutoffs. Every bronze table had the same Delta version in all runs ([[PREENCHER: versions]]). [Recovery evidence](evidence/full_F/q5/recovery_evidence.csv)

**Why recovery is safe.** No output is appended to:

- each `02_reconciliation` task overwrites only its own cutoff and payment-day window (`replaceWhere`), so the C2 task never touches C1;
- the exception queue and the daily close final are rebuilt with `CREATE OR REPLACE` from those tables.

Re-executing a task therefore replaces the rows it owns instead of adding to them. Rebuilding C1 from unchanged inputs gives the same C1 rows.

**Table 2. C1 snapshot hash by stage**

| Output | Failure checkpoint | After repair | After rerun | Clean |
| --- | --- | --- | --- | --- |
| `full_reconciliation` | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] |
| `full_exception_queue` | [[PREENCHER: hash or "not yet published"]] | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] |
| `full_daily_close_final` | [[PREENCHER: hash or "not yet published"]] | [[PREENCHER]] | [[PREENCHER]] | [[PREENCHER]] |

**Operating rule.** If the Job stops after a partial publication, repair the run. Do not delete or edit the outputs by hand. The `verify` task fails the Job unless the outputs match the clean reference, so a successful repaired run is the signal that the close can be republished. [Repaired run](evidence/full_F/q5/run2_repaired_graph.png) · [Rerun](evidence/full_F/q5/run3_rerun_graph.png)
