/* EXAMPLE: built-table checks (toy sales shape). Replace {schema}, table and column names.
   Returns ONE row. conservation_diff, clean_violations, clean_duplicate_keys and gold_violations must all be 0.
   Violation checks are NULL-safe on purpose: a plain "quantity <= 0" would never count a NULL quantity.
   No quarantine table? Replace quarantine_cnt with the number of bronze rows failing the rules, and report that as a finding. */
WITH counts AS (
  SELECT
    (SELECT COUNT(*) FROM {schema}.bronze_sales) AS bronze_cnt,
    (SELECT COUNT(*) FROM {schema}.silver_clean) AS clean_cnt,
    (SELECT COUNT(*) FROM {schema}.silver_quarantine) AS quarantine_cnt,
    (SELECT COUNT(*) FROM {schema}.silver_clean
       WHERE toy_id IS NULL
          OR quantity IS NULL OR quantity <= 0
          OR unit_price IS NULL OR unit_price <= 0) AS clean_violations,
    (SELECT COUNT(*) FROM {schema}.silver_clean)
      - (SELECT COUNT(DISTINCT transaction_id) FROM {schema}.silver_clean) AS clean_duplicate_keys,
    (SELECT COUNT(*) FROM {schema}.gold_top_toys
       WHERE toy_id IS NULL
          OR total_units_sold IS NULL OR total_units_sold <= 0
          OR total_revenue IS NULL OR total_revenue <= 0) AS gold_violations
)
SELECT
  bronze_cnt,
  clean_cnt,
  quarantine_cnt,
  bronze_cnt - (clean_cnt + quarantine_cnt) AS conservation_diff,
  clean_violations,
  clean_duplicate_keys,
  gold_violations
FROM counts
