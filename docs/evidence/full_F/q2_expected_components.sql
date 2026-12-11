-- Decomposes expected for D (2026-01-31) into captures, reversals and completed refunds, per cutoff and currency.
-- Uses the source_row_ids stored in full_reconciliation, so it only counts the events the close actually used.
-- An event with conflicting amounts counts 0; an invalid amount counts 0 (same rules as 02_reconciliation).
-- Check: CAPTURE - REVERSAL - REFUND equals sum(expected_amount_minor) for every cutoff and currency.
WITH r AS (
  SELECT cutoff_name, currency_cd, id
  FROM workspace.bdcc_f.full_reconciliation LATERAL VIEW explode(source_row_ids) e AS id
  WHERE payment_day = DATE'2026-01-31' AND status <> 'UNLINKED'),
pe AS (
  SELECT DISTINCT r.cutoff_name, r.currency_cd, p.processor_system AS s, p.event_id AS k,
         p.event_type AS t, p.amount_minor AS a
  FROM r JOIN workspace.bdcc_f.full_processor_events p ON p.source_row_id = r.id
  WHERE p.event_type IN ('CAPTURE', 'REVERSAL')
    AND try_cast(p.effective_at AS TIMESTAMP) IS NOT NULL),   -- invalid-timestamp captures are kept for traceability only
rf AS (
  SELECT DISTINCT r.cutoff_name, r.currency_cd, f.processor_system AS s, f.refund_id AS k,
         'REFUND' AS t, f.amount_minor AS a
  FROM r JOIN workspace.bdcc_f.full_refund_events f ON f.source_row_id = r.id),
ev AS (
  SELECT cutoff_name, currency_cd, s, k, t,
         CASE WHEN count(DISTINCT a) > 1 THEN 0 ELSE coalesce(try_cast(max(a) AS BIGINT), 0) END AS amt
  FROM (SELECT * FROM pe UNION ALL SELECT * FROM rf)
  GROUP BY cutoff_name, currency_cd, s, k, t)
SELECT cutoff_name, currency_cd, t AS component, count(*) AS events, sum(amt) AS amount_minor
FROM ev GROUP BY cutoff_name, currency_cd, t ORDER BY cutoff_name, currency_cd, component;
