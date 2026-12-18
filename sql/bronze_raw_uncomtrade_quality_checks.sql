SELECT
  "refYear",
  "refMonth",
  TRIM("period") AS period,
  "reporterCode",
  TRIM("reporterISO") AS "reporterISO",
  TRIM("reporterDesc"),
  "flowCode",
  "partnerCode",
  TRIM("partnerISO") AS "partnerISO",
  TRIM("partnerDesc") AS "partnerDesc",
  "partner2Code",
  "cmdCode",
  TRIM("cmdDesc") AS "cmdDesc",
  "aggrLevel",
  "qtyUnitCode",
  "qty",
  "isQtyEstimated",
  "netWgt",
  "cifvalue",
  "fobvalue",
  "primaryValue"
FROM bronze.raw_uncomtrade_data;

SELECT DISTINCT "refYear"
FROM bronze.raw_uncomtrade_data

SELECT DISTINCT "refMonth"
FROM bronze.raw_uncomtrade_data

SELECT DISTINCT "period"
FROM bronze.raw_uncomtrade_data


SELECT DISTINCT "period"::INT
FROM bronze.raw_uncomtrade_data
WHERE "period"::INT != "refYear"


SELECT DISTINCT "reporterCode"
FROM bronze.raw_uncomtrade_data


SELECT DISTINCT "reporterDesc"
FROM bronze.raw_uncomtrade_data

SELECT DISTINCT "flowCode"
FROM bronze.raw_uncomtrade_data


SELECT DISTINCT "partnerCode"
FROM bronze.raw_uncomtrade_data
WHERE "partnerCode" <= 0

SELECT * FROM bronze.raw_uncomtrade_data
WHERE "partnerCode" = 0


SELECT DISTINCT "partnerISO"
FROM bronze.raw_uncomtrade_data
ORDER BY "partnerISO"


SELECT DISTINCT "partnerDesc"
FROM bronze.raw_uncomtrade_data
ORDER BY "partnerDesc"

SELECT DISTINCT "partnerDesc", "partnerISO"
FROM bronze.raw_uncomtrade_data
ORDER BY "partnerDesc", "partnerISO"


SELECT DISTINCT "partner2Code"
FROM bronze.raw_uncomtrade_data


SELECT DISTINCT "cmdCode"
FROM BRONZE.raw_uncomtrade_data

SELECT DISTINCT "cmdDesc"
FROM BRONZE.raw_uncomtrade_data


SELECT "cmdDesc"
FROM bronze.raw_uncomtrade_data
WHERE TRIM("cmdDesc") != "cmdDesc"


SELECT DISTINCT "aggrLevel"
FROM bronze.raw_uncomtrade_data


SELECT DISTINCT "qtyUnitCode"
FROM bronze.raw_uncomtrade_data
ORDER BY "qtyUnitCode"


SELECT * FROM bronze.raw_uncomtrade_data
WHERE "qtyUnitCode" = -1


SELECT DISTINCT qty
FROM BRONZE.raw_uncomtrade_data
WHERE qty <= 0


SELECT * FROM bronze.raw_uncomtrade_data
WHERE qty = 0 AND "qtyUnitCode" != -1


SELECT DISTINCT "isQtyEstimated"
FROM bronze.raw_uncomtrade_data


SELECT DISTINCT "netWgt"
FROM BRONZE.raw_uncomtrade_data
WHERE "netWgt" <= 0 OR "netWgt" IS NULL

SELECT *
FROM BRONZE.raw_uncomtrade_data
WHERE "netWgt" <= 0 OR "netWgt" IS NULL 
ORDER BY "netWgt"



SELECT DISTINCT cifvalue
FROM bronze.raw_uncomtrade_data
WHERE cifvalue <= 0


SELECT COUNT(*)
FROM BRONZE.raw_uncomtrade_data
WHERE cifvalue = 0


SELECT DISTINCT fobvalue
FROM bronze.raw_uncomtrade_data
WHERE fobvalue <= 0



SELECT "primaryValue"
FROM bronze.raw_uncomtrade_data
WHERE "primaryValue" <= 0