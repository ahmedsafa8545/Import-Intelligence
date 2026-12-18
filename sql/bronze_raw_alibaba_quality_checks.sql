SELECT
  "HS6",
  "Keyword",
  "Product Name",
  "Is Relevant",
  CASE 
    WHEN "Currency" = '$' THEN 'USD'
    ELSE "Currency"
  END AS "Currency",
  "Price Min",
  "Price Max",
  "MOQ",
  regexp_replace("MOQ", '^Min\. order: ([0-9.]+).*$', '\1')::numeric AS "MOQs",
  trim(regexp_replace("MOQ", '^Min\. order: [0-9.]+ ?', '')) AS "Unit",
  "Supplier",
  "Supplier Info",
  (CASE
    WHEN "Rating" = 'No Rating' THEN NULL
    ELSE "Rating"
  END)::numeric AS "Rating",
  CASE 
    WHEN "Rating" = 'No Rating' THEN 1WITH raw_alibaba AS(
  SELECT
    "HS6",
    "Keyword",
    "Product Name",
    "Is Relevant",
    CASE
      WHEN "Currency" = '$' THEN 'USD'
      ELSE "Currency"
    END AS "Currency",
    "Price Min",
    "Price Max",
    "MOQ",
    regexp_replace("MOQ", '^Min\. order: ([0-9.]+).*$', '\1')::numeric AS "MOQs",
    trim(regexp_replace("MOQ", '^Min\. order: [0-9.]+ ?', '')) AS "Unit",
    "Supplier",
    "Supplier Info",
    (CASE
      WHEN "Rating" = 'No Rating' THEN NULL
      ELSE "Rating"
    END)::numeric AS "Rating",
    CASE
      WHEN "Rating" = 'No Rating' THEN 1
      ELSE 0
    END AS No_Rating,
    "Reviews Count",
    "Product URL"
  FROM bronze.alibaba_products)
SELECT
  "HS6",
    "Keyword",
    "Product Name",
    "Is Relevant",
    "Currency",
    "Price Min",
    "Price Max",
    "MOQ",
    CASE
      WHEN right("Unit", 1) = 's' THEN left("Unit", length("Unit") - 1)
      ELSE "Unit"
    END AS "Unit",
    "Supplier",
    regexp_replace(split_part("Supplier Info", ' | ', 1), '[^0-9]', '', 'g')::numeric AS supplier_years,
    split_part("Supplier Info", ' | ', 2) AS supplier_country,
    CASE
      WHEN split_part("Supplier Info", ' | ', 3) = '' THEN NULL
      ELSE split_part(split_part("Supplier Info", ' | ', 3), '/', 1)::numeric
    END AS supplier_rating,
    CASE
      WHEN split_part("Supplier Info", ' | ', 4) = '' THEN NULL
      ELSE replace(replace(split_part("Supplier Info", ' | ', 4), '(', ''), ')', '')::numeric
    END AS supplier_reviews,
    "Rating",
    No_Rating,
    "Reviews Count",
    "Product URL"
  FROM raw_alibaba

SELECT "HS6"
FROM bronze.alibaba_products
WHERE LENGTH("HS6") > 6 OR LENGTH("HS6") < 6

SELECT "HS6"
FROM bronze.alibaba_products
WHERE "HS6" IS NULL


SELECT DISTINCT "Keyword"
FROM bronze.alibaba_products


SELECT TRIM("Keyword")
FROM bronze.alibaba_products
WHERE TRIM("Keyword") != "Keyword"


SELECT DISTINCT "Product Name"
FROM bronze.alibaba_products
ORDER BY "Product Name"


SELECT TRIM("Product Name")
FROM bronze.alibaba_products
WHERE TRIM("Product Name") != "Product Name"


SELECT DISTINCT "Is Relevant"
FROM bronze.alibaba_products


SELECT DISTINCT "Currency"
FROM bronze.alibaba_products


SELECT DISTINCT
CASE 
    WHEN "Currency" = '$' THEN 'USD'
    ELSE "Currency"
  END AS "Currency"
  FROM BRONZE.alibaba_products


SELECT "Price Min", "Price Max"
FROM bronze.alibaba_products
WHERE "Price Min" > "Price Max"


SELECT "Price Min"
FROM bronze.alibaba_products
ORDER BY "Price Min"


SELECT "Price Max"
FROM bronze.alibaba_products
ORDER BY "Price Max"


SELECT "MOQ"
FROM bronze.alibaba_products



SELECT DISTINCT "Supplier"
FROM bronze.alibaba_products
ORDER BY "Supplier"


SELECT TRIM("Supplier")
FROM bronze.alibaba_products
WHERE TRIM("Supplier") != "Supplier"


SELECT DISTINCT "Supplier Info"
FROM bronze.alibaba_products
ORDER BY "Supplier Info"



SELECT DISTINCT "Rating"
FROM bronze.alibaba_products
ORDER BY "Rating"


SELECT DISTINCT "Reviews Count"
FROM bronze.alibaba_products
ORDER BY "Reviews Count"


SELECT TRIM("Product URL")
FROM bronze.alibaba_products
WHERE TRIM("Product URL") != "Product URL" OR "Product URL" IS NULL
    ELSE 0
  END AS No_Rating,
  "Reviews Count",
  "Product URL"
FROM bronze.alibaba_products;


SELECT "HS6"
FROM bronze.alibaba_products
WHERE LENGTH("HS6") > 6 OR LENGTH("HS6") < 6

SELECT "HS6"
FROM bronze.alibaba_products
WHERE "HS6" IS NULL


SELECT DISTINCT "Keyword"
FROM bronze.alibaba_products


SELECT TRIM("Keyword")
FROM bronze.alibaba_products
WHERE TRIM("Keyword") != "Keyword"


SELECT DISTINCT "Product Name"
FROM bronze.alibaba_products
ORDER BY "Product Name"


SELECT TRIM("Product Name")
FROM bronze.alibaba_products
WHERE TRIM("Product Name") != "Product Name"


SELECT DISTINCT "Is Relevant"
FROM bronze.alibaba_products


SELECT DISTINCT "Currency"
FROM bronze.alibaba_products


SELECT DISTINCT
CASE 
    WHEN "Currency" = '$' THEN 'USD'
    ELSE "Currency"
  END AS "Currency"
  FROM BRONZE.alibaba_products


SELECT "Price Min", "Price Max"
FROM bronze.alibaba_products
WHERE "Price Min" > "Price Max"


SELECT "Price Min"
FROM bronze.alibaba_products
ORDER BY "Price Min"


SELECT "Price Max"
FROM bronze.alibaba_products
ORDER BY "Price Max"


SELECT "MOQ"
FROM bronze.alibaba_products



SELECT DISTINCT "Supplier"
FROM bronze.alibaba_products
ORDER BY "Supplier"


SELECT TRIM("Supplier")
FROM bronze.alibaba_products
WHERE TRIM("Supplier") != "Supplier"


SELECT DISTINCT "Supplier Info"
FROM bronze.alibaba_products
ORDER BY "Supplier Info"



SELECT DISTINCT "Rating"
FROM bronze.alibaba_products
ORDER BY "Rating"


SELECT DISTINCT "Reviews Count"
FROM bronze.alibaba_products
ORDER BY "Reviews Count"


SELECT TRIM("Product URL")
FROM bronze.alibaba_products
WHERE TRIM("Product URL") != "Product URL" OR "Product URL" IS NULL