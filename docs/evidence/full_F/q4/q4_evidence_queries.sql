-- Read-only queries that produced the CSVs in this folder (run in the Databricks SQL editor, 11 Dec 2026).

-- q4_medians_by_session.csv: median per notebook session (run_started) and configuration
SELECT run_started, count_if(round > 0) AS timed_rows,   -- round 0 = warm-up / one-off rows (logged from 11 Dec)
       round(median(CASE WHEN workload='W1' AND configuration='csv'      THEN seconds END), 2) AS w1_csv_median_s,
       round(median(CASE WHEN workload='W1' AND configuration='plain'    THEN seconds END), 2) AS w1_plain_median_s,
       round(median(CASE WHEN workload='W1' AND configuration='by_date'  THEN seconds END), 2) AS w1_by_date_median_s,
       round(median(CASE WHEN workload='W2' AND configuration='baseline' THEN seconds END), 2) AS w2_baseline_median_s,
       round(median(CASE WHEN workload='W2' AND configuration='snapshot' THEN seconds END), 2) AS w2_snapshot_median_s
FROM workspace.bdcc_f.q4_full_timings GROUP BY run_started ORDER BY run_started;

-- q4_summary_session_<run_started>.csv: one session (2026-12-11T20:46:51+00:00 is the final session quoted in the notebook
-- text and in the report; 2026-12-08T19:08:19+00:00 and 2026-12-11T16:57:22+00:00 are earlier sessions kept for reference)
SELECT workload, configuration, count(*) AS rows, round(median(seconds), 2) AS median_s,
       round(min(seconds), 2) AS min_s, round(max(seconds), 2) AS max_s
FROM workspace.bdcc_f.q4_full_timings WHERE run_started = '2026-12-11T20:46:51+00:00'
GROUP BY workload, configuration;

-- q4_w2_trace_check_c2.csv: trace from the materialised snapshot (left) vs full_exception_queue at C2 (right)
SELECT payment_day, count_if(reason <> 'PENDING') AS blocking, count_if(reason = 'OVERDUE') AS overdue,
       count_if(reason = 'OVERSETTLED') AS oversettled, count_if(reason = 'UNLINKED') AS unlinked,
       count_if(reason NOT IN ('OVERDUE','OVERSETTLED','UNLINKED','PENDING')) AS data_quality
FROM (SELECT payment_day, explode(CASE WHEN dq_issue THEN dq_reasons ELSE array(status) END) AS reason
      FROM workspace.bdcc_f.q4_full_recon_c2_snapshot
      WHERE dq_issue OR status IN ('PENDING','OVERDUE','OVERSETTLED','UNLINKED'))
GROUP BY payment_day ORDER BY payment_day;

SELECT payment_day, count_if(is_blocking) AS blocking, count_if(reason = 'OVERDUE') AS overdue,
       count_if(reason = 'OVERSETTLED') AS oversettled, count_if(reason = 'UNLINKED') AS unlinked,
       count_if(reason NOT IN ('OVERDUE','OVERSETTLED','UNLINKED','PENDING')) AS data_quality
FROM workspace.bdcc_f.full_exception_queue
WHERE cutoff_name = 'C2' AND payment_day BETWEEN DATE'2026-01-25' AND DATE'2026-01-31'
GROUP BY payment_day ORDER BY payment_day;

-- q4_snapshot_history.csv: every write of the snapshot table
SELECT version, timestamp, operation, operationMetrics FROM (DESCRIBE HISTORY workspace.bdcc_f.q4_full_recon_c2_snapshot)
ORDER BY version;
