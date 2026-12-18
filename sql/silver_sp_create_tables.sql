CREATE OR REPLACE PROCEDURE silver.sp_create_tables()
LANGUAGE plpgsql
AS $$
BEGIN
  RAISE NOTICE 'Dropping and creating silver.comtrade_imports...';
  DROP TABLE IF EXISTS silver.comtrade_imports;
  CREATE TABLE silver.comtrade_imports (
    refYear        integer,
    refMonth       integer,
    period          text,
    reporterCode   integer,
    reporterISO    text,
    reporterDesc   text,
    flowCode       text,
    partnerCode    integer,
    partnerISO     text,
    partnerDesc    text,
    cmdCode        text,
    cmdDesc        text,
    aggrLevel      integer,
    qtyUnitCode    integer,
    qty             numeric,
    isQtyEstimated boolean,
    netWgt         numeric,
    cifvalue       numeric,
    fobvalue       numeric,
    primaryvalue   numeric,
    _transformed_at timestamp DEFAULT current_timestamp
  );

  RAISE NOTICE 'Dropping and creating silver.tariff_taxes...';
  DROP TABLE IF EXISTS silver.tariff_taxes;
  CREATE TABLE silver.tariff_taxes (
    hs_code_10 TEXT,
    hs_code TEXT,
    type INT,
    chapter INT,
    source TEXT,
    customs_pct NUMERIC(10,4),
    customs_flag INT,
    customs_specific_amount NUMERIC(10,4),
    vat_pct NUMERIC(10,4),
    vat_flag INT,
    schedule_pct NUMERIC(10,4),
    schedule_flag INT,
    fee_pct NUMERIC(10,4),
    fee_flag INT,
    health_insurance_pct NUMERIC(10,4),
    health_insurance_amount NUMERIC(10,4),
    _transformed_at TIMESTAMP DEFAULT current_timestamp
  );

  RAISE NOTICE 'Dropping and creating silver.fx_rates...';
  DROP TABLE IF EXISTS silver.fx_rates;
  CREATE TABLE silver.fx_rates (
    date DATE,
    base VARCHAR(5),
    quote VARCHAR(5),
    rate FLOAT,
    _transformed_at TIMESTAMP DEFAULT current_timestamp
  );

  RAISE NOTICE 'Dropping and creating silver.alibaba_products...';
  DROP TABLE IF EXISTS silver.alibaba_products;
  CREATE TABLE silver.alibaba_products (
    "HS6"              text,
    "Keyword"          text,
    "Product Name"     text,
    "Is Relevant"      boolean,
    "Currency"         text,
    "Price Min"        numeric,
    "Price Max"        numeric,
    "MOQ"              text,
    "Unit"             text,
    "Supplier"         text,
    supplier_years     numeric,
    supplier_country   text,
    supplier_rating    numeric,
    supplier_reviews   numeric,
    "Rating"           numeric,
    No_Rating          integer,
    "Reviews Count"    text,
    "Product URL"      text,
    _transformed_at    timestamptz DEFAULT now()
  );

  RAISE NOTICE 'Done.';
END;
$$;