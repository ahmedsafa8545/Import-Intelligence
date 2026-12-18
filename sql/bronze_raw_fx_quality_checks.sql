CREATE PROCEDURE bronze.proc_raw_fx_quality
  SELECT 
    date,
    base,
    quote,
    rate
  FROM bronze.raw_fx_data;

  SELECT date 
  FROM bronze.raw_fx_data
  WHERE date > '2026-12-12' OR date IS NULL;

  SELECT date
  FROM bronze.raw_fx_data
  ORDER BY date
  LIMIT 5;

  SELECT DISTINCT base
  FROM bronze.raw_fx_data

  SELECT base
  FROM bronze.raw_fx_data
  WHERE TRIM(base) != base

  SELECT DISTINCT quote
  FROM bronze.raw_fx_data

  SELECT rate
  FROM bronze.raw_fx_data
  WHERE rate <= 0

  SELECT rate
  FROM bronze.raw_fx_data
  WHERE rate IS NULL

  SELECT rate
  FROM bronze.raw_fx_data
  WHERE rate >= 60