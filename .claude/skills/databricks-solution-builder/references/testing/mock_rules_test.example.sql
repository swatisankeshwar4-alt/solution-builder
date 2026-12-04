/* EXAMPLE: mock-data test for pipeline quality rules (toy sales shape).
   Copy the shape, not the names. Use YOUR pipeline's exact predicates.
   Returns only mismatches. Zero rows = pass.
   now_ts is fixed so the test gives the same answer every day (the pipeline uses current_timestamp()). */
WITH params AS (
  SELECT TIMESTAMP '2026-12-03 12:00:00' AS now_ts
),
toys AS (
  SELECT * FROM VALUES ('TOY-101'), ('TOY-102') AS t(toy_id)
),
mock AS (
  SELECT * FROM VALUES
    ('S01', 'TOY-101', 2,    34.99, TIMESTAMP '2026-12-01 10:00:00', 'clean'),
    ('S02', CAST(NULL AS STRING), 1, 10.00, TIMESTAMP '2026-12-01 10:00:00', 'missing_toy_id'),
    ('S03', 'TOY-999', 1,    10.00, TIMESTAMP '2026-12-01 10:00:00', 'missing_toy_id'),
    ('S04', 'TOY-101', 0,    10.00, TIMESTAMP '2026-12-01 10:00:00', 'non_positive_quantity'),
    ('S05', 'TOY-101', CAST(NULL AS INT), 10.00, TIMESTAMP '2026-12-01 10:00:00', 'non_positive_quantity'),
    ('S06', 'TOY-101', -2,   10.00, TIMESTAMP '2026-12-01 10:00:00', 'non_positive_quantity'),
    ('S07', 'TOY-102', 1,    0.00,  TIMESTAMP '2026-12-01 10:00:00', 'invalid_price'),
    ('S08', 'TOY-102', 1,    CAST(NULL AS DOUBLE), TIMESTAMP '2026-12-01 10:00:00', 'invalid_price'),
    ('S09', 'TOY-102', 1,    10.00, CAST(NULL AS TIMESTAMP), 'invalid_timestamp'),
    ('S10', 'TOY-102', 1,    10.00, TIMESTAMP '2026-12-20 10:00:00', 'invalid_timestamp'),
    ('S11', CAST(NULL AS STRING), 0, 10.00, TIMESTAMP '2026-12-01 10:00:00', 'missing_toy_id'),
    ('S12', 'TOY-101', 1,    0.01,  TIMESTAMP '2026-12-03 12:00:00', 'clean'),
    ('S13', 'TOY-101', 0,    CAST(NULL AS DOUBLE), TIMESTAMP '2026-12-01 10:00:00', 'non_positive_quantity')
  AS m(sale_id, toy_id, quantity, unit_price_usd, sale_timestamp, expected_bucket)
),
classified AS (
  SELECT
    m.sale_id,
    m.expected_bucket,
    /* COALESCE(..., FALSE) turns a NULL result into FALSE, so a NULL can never hide a mismatch */
    /* clean = the pipeline's expectations, copied exactly */
    COALESCE(m.toy_id IS NOT NULL
      AND t.toy_id IS NOT NULL
      AND m.quantity IS NOT NULL AND m.quantity > 0
      AND m.unit_price_usd IS NOT NULL AND m.unit_price_usd > 0
      AND m.sale_timestamp IS NOT NULL AND m.sale_timestamp <= p.now_ts, FALSE) AS is_clean,
    /* bad = the quarantine filter, copied exactly */
    COALESCE(m.toy_id IS NULL OR t.toy_id IS NULL
      OR m.quantity IS NULL OR m.quantity <= 0
      OR m.unit_price_usd IS NULL OR m.unit_price_usd <= 0
      OR m.sale_timestamp IS NULL OR m.sale_timestamp > p.now_ts, FALSE) AS is_bad,
    /* reason priority, copied exactly */
    CASE
      WHEN m.toy_id IS NULL OR t.toy_id IS NULL THEN 'missing_toy_id'
      WHEN m.quantity IS NULL OR m.quantity <= 0 THEN 'non_positive_quantity'
      WHEN m.unit_price_usd IS NULL OR m.unit_price_usd <= 0 THEN 'invalid_price'
      ELSE 'invalid_timestamp'
    END AS bad_reason
  FROM mock m
  CROSS JOIN params p
  LEFT JOIN toys t ON m.toy_id = t.toy_id
)
SELECT
  sale_id,
  expected_bucket,
  CASE WHEN is_clean THEN 'clean' ELSE bad_reason END AS actual_bucket,
  is_clean,
  is_bad
FROM classified
WHERE is_clean = is_bad
   OR (CASE WHEN is_clean THEN 'clean' ELSE bad_reason END) <> expected_bucket
