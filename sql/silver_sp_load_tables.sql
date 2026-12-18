CREATE OR REPLACE PROCEDURE silver.sp_load_tables()
LANGUAGE plpgsql
AS $$
BEGIN
  RAISE NOTICE 'Truncating and loading silver.comtrade_imports...';
  TRUNCATE silver.comtrade_imports;
  INSERT INTO silver.comtrade_imports (
    refYear, refMonth, period, reporterCode, reporterISO, reporterDesc,
    flowCode, partnerCode, partnerISO, partnerDesc, cmdCode, cmdDesc,
    aggrLevel, qtyUnitCode, qty, isQtyEstimated, netWgt,
    cifvalue, fobvalue, "primaryvalue"
  )
  SELECT
    "refYear", "refMonth", TRIM("period"),
    "reporterCode", TRIM("reporterISO"), TRIM("reporterDesc"),
    "flowCode", "partnerCode", TRIM("partnerISO"), TRIM("partnerDesc"),
    "cmdCode", TRIM("cmdDesc"), "aggrLevel", "qtyUnitCode",
    "qty", "isQtyEstimated", "netWgt", "cifvalue", "fobvalue", "primaryValue"
  FROM bronze.raw_uncomtrade_data;

  RAISE NOTICE 'Truncating and loading silver.tariff_taxes...';
  TRUNCATE silver.tariff_taxes;
  INSERT INTO silver.tariff_taxes (
    hs_code_10, hs_code, type, chapter, source,
    customs_pct, customs_flag, customs_specific_amount,
    vat_pct, vat_flag,
    schedule_pct, schedule_flag,
    fee_pct, fee_flag,
    health_insurance_pct, health_insurance_amount
  )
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
    left(replace(hs_code, '/', ''), 10) AS hs_code_10,
    left(replace(hs_code, '/', ''), 6) AS hs_code,
    type, chapter, source,
    (array_agg(num ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الوارد' AND unit = 'percent'))[1] AS customs_pct,
    coalesce((array_agg(1 ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الوارد' AND unit = 'percent'))[1], 0) AS customs_flag,
    (array_agg(num ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الوارد' AND unit = 'amount'))[1] AS customs_specific_amount,
    (array_agg(num ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة قيمه مضافه' AND unit = 'percent'))[1] AS vat_pct,
    coalesce((array_agg(1 ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة قيمه مضافه' AND unit = 'percent'))[1], 0) AS vat_flag,
    (array_agg(num ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الجدول' AND unit = 'percent'))[1] AS schedule_pct,
    coalesce((array_agg(1 ORDER BY ord) FILTER (WHERE tax_name = 'ضريبة الجدول' AND unit = 'percent'))[1], 0) AS schedule_flag,
    (array_agg(num ORDER BY ord) FILTER (WHERE tax_name LIKE 'رسم محصلة%' AND unit = 'percent'))[1] AS fee_pct,
    coalesce((array_agg(1 ORDER BY ord) FILTER (WHERE tax_name LIKE 'رسم محصلة%' AND unit = 'percent'))[1], 0) AS fee_flag,
    (array_agg(num ORDER BY ord) FILTER (WHERE tax_name LIKE 'تامين صحى%' AND unit = 'percent'))[1] AS health_insurance_pct,
    (array_agg(num ORDER BY ord) FILTER (WHERE tax_name LIKE 'تامين صحى%' AND unit = 'amount'))[1] AS health_insurance_amount
  FROM parsed
  GROUP BY hs_code, type, chapter, source;

  RAISE NOTICE 'Truncating and loading silver.fx_rates...';
  TRUNCATE silver.fx_rates;
  INSERT INTO silver.fx_rates
    SELECT  
      date,
      base,
      quote,
      rate
    FROM bronze.raw_fx_data;

  RAISE NOTICE 'Truncating and loading silver.alibaba_products...';
  TRUNCATE silver.alibaba_products;
  WITH raw_alibaba AS(
    SELECT
      "HS6", "Keyword", "Product Name", "Is Relevant",
      CASE WHEN "Currency" = '$' THEN 'USD' ELSE "Currency" END AS "Currency",
      "Price Min", "Price Max", "MOQ",
      trim(regexp_replace("MOQ", '^Min\. order: [0-9.]+ ?', '')) AS "Unit",
      "Supplier", "Supplier Info",
      (CASE WHEN "Rating" = 'No Rating' THEN NULL ELSE "Rating" END)::numeric AS "Rating",
      CASE WHEN "Rating" = 'No Rating' THEN 1 ELSE 0 END AS No_Rating,
      "Reviews Count", "Product URL"
    FROM bronze.alibaba_products)
  INSERT INTO silver.alibaba_products (
    "HS6", "Keyword", "Product Name", "Is Relevant", "Currency",
    "Price Min", "Price Max", "MOQ", "Unit", "Supplier",
    supplier_years, supplier_country, supplier_rating, supplier_reviews,
    "Rating", No_Rating, "Reviews Count", "Product URL"
  )
  SELECT
    "HS6", "Keyword", "Product Name", "Is Relevant", "Currency",
    "Price Min", "Price Max", "MOQ",
    CASE WHEN right("Unit", 1) = 's' THEN left("Unit", length("Unit") - 1) ELSE "Unit" END,
    "Supplier",
    regexp_replace(split_part("Supplier Info", ' | ', 1), '[^0-9]', '', 'g')::numeric,
    split_part("Supplier Info", ' | ', 2),
    CASE WHEN split_part("Supplier Info", ' | ', 3) = ''
         THEN NULL ELSE split_part(split_part("Supplier Info", ' | ', 3), '/', 1)::numeric END,
    CASE WHEN split_part("Supplier Info", ' | ', 4) = ''
         THEN NULL ELSE replace(replace(split_part("Supplier Info", ' | ', 4), '(', ''), ')', '')::numeric END,
    "Rating", No_Rating, "Reviews Count", "Product URL"
  FROM raw_alibaba;

  RAISE NOTICE 'Done.';
END;
$$;