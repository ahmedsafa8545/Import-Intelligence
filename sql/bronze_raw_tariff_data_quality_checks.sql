SELECT COUNT(*)
FROM bronze.raw_tariff_data;

SELECT 
  type,
  chapter,
  hs_code,
  tax,
  _source
FROM bronze.raw_tariff_data;


SELECT tax
FROM bronze.raw_tariff_data
WHERE tax::text LIKE '%0%';

SELECT DISTINCT tax
FROM bronze.raw_tariff_data;


WITH base AS (
  SELECT hs_code, type, chapter, _source AS source, tax
  FROM bronze.raw_tariff_data
),
lines AS (
  SELECT
    hs_code, type, chapter, source, ord,
    btrim(split_part(elem, ':', 1)) AS tax_name,
    btrim(split_part(elem, ':', 2)) AS tax_value
  FROM base
  LEFT JOIN LATERAL jsonb_array_elements_text(tax) WITH ORDINALITY AS t(elem, ord) ON true
),
parsed AS (
  SELECT
    hs_code, type, chapter, source, ord, tax_name, tax_value,
    CASE
      WHEN tax_value LIKE '%صفر%' THEN 0
      WHEN tax_value ~ '[0-9]' THEN (regexp_match(tax_value, '([0-9]+(\.[0-9]+)?)'))[1]::numeric
    END AS num,
    CASE
      WHEN tax_value LIKE '%\%%' THEN 'percent'
      WHEN tax_value LIKE '%جنية%' THEN 'amount'
      ELSE 'other'
    END AS unit
  FROM lines
)
SELECT
  left(replace(hs_code, '/', ''), 6) AS hs_code,
  type,
  chapter,
  source,
  (array_agg(num ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الوارد' AND unit = 'percent'))[1] AS customs_pct,
  coalesce((array_agg(1 ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الوارد' AND unit = 'percent'))[1], 0) AS customs_flag,
  (array_agg(num ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة قيمه مضافه' AND unit = 'percent'))[1] AS vat_pct,
  coalesce((array_agg(1 ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة قيمه مضافه' AND unit = 'percent'))[1], 0) AS vat_flag,
  (array_agg(num ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الجدول' AND unit = 'percent'))[1] AS schedule_pct,
  coalesce((array_agg(1 ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الجدول' AND unit = 'percent'))[1], 0) AS schedule_flag,
  (array_agg(num ORDER BY ord) FILTER (WHERE tax_name LIKE 'رسم محصلة%' AND unit = 'percent'))[1] AS fee_pct,
  coalesce((array_agg(1 ORDER BY ord) FILTER (WHERE tax_name LIKE 'رسم محصلة%' AND unit = 'percent'))[1], 0) AS fee_flag,
  (array_agg(tax_value ORDER BY ord) FILTER (WHERE tax_name LIKE 'تامين صحى%'))[1] AS health_insurance_raw,
  (array_agg(tax_value ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الوارد' AND unit = 'amount'))[1] AS customs_specific_raw
FROM parsed
GROUP BY hs_code, type, chapter, source;

SELECT count(*) AS rows,
       count(DISTINCT (hs_code, type, chapter)) AS items
FROM bronze.raw_tariff_data;
