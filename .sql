-- 2a. Top 5 Inpatient Hospitals in California
-- Write a query to identify the top 5 hospitals in California with the highest total inpatient discharges between 2011 and 2013. 
SELECT
	H.HOSPITAL_NAME AS "HOSPITAL NAME",
	SUM(I.TOTAL_DISCHARGES) AS "TOTAL DISCARGES"
FROM
	HOSPITALS H
JOIN 
	INPATIENTCHARGES I ON
	H.PROVIDER_ID = I.PROVIDER_ID
WHERE 
	H.STATE = 'CA'
	AND YEAR BETWEEN 2011 AND 2013
GROUP BY
	HOSPITAL_NAME
ORDER BY 
	"TOTAL DISCARGES" DESC
LIMIT 5;


----------------------------------------------------------------------------------------------------------------------
--2b. Top 3 Hospitals in each State
--Write a query to rank the top 3 hospitals in each state based on their average total inpatient payments.

WITH HOSPITALRANK AS (
SELECT
	H.STATE,
	H.HOSPITAL_NAME,
	AVG(IC.AVERAGE_TOTAL_PAYMENTS) AS AVERAGE_INPATIENT_PAYMENTS,
	RANK() OVER (PARTITION BY H.STATE
ORDER BY
	AVG(IC.AVERAGE_TOTAL_PAYMENTS) DESC) AS RN
FROM
	HOSPITALS AS H
JOIN
        INPATIENTCHARGES AS IC ON
	H.PROVIDER_ID = IC.PROVIDER_ID
GROUP BY
	H.STATE,
	H.HOSPITAL_NAME
)
SELECT
	STATE AS "STATE",
	HOSPITAL_NAME AS "HOSPITAL NAME",
	AVERAGE_INPATIENT_PAYMENTS AS "AVERAGE INPATIENT PAYMENTS",
	RN AS "RANK"
FROM
	HOSPITALRANK
WHERE
	RN <= 3
ORDER BY
	STATE,
	RN;


-------------------------------------------------------------------------------------------------------------------
--2c. Cities that exceed $50,000 for all services
--Write a query to list all cities where the combined average total payments for inpatient and outpatient services exceeded $50,000 in 2013.

SELECT
	H.CITY AS "CITY",
	SUM(COALESCE(I.AVG_TOTAL_INPATIENT_PAYMENTS, 0) + COALESCE(O.AVG_TOTAL_OUTPATIENT_PAYMENTS, 0)) AS "COMBINED AVERAGE TOTAL PAYMENTS"
FROM
	HOSPITALS AS H
LEFT JOIN (
	SELECT
		PROVIDER_ID,
		AVG(AVERAGE_TOTAL_PAYMENTS) AS AVG_TOTAL_INPATIENT_PAYMENTS
	FROM
		INPATIENTCHARGES
	WHERE
		YEAR = 2013
	GROUP BY
		PROVIDER_ID
) AS I ON
	H.PROVIDER_ID = I.PROVIDER_ID
LEFT JOIN (
	SELECT
		PROVIDER_ID,
		AVG(AVERAGE_TOTAL_PAYMENTS) AS AVG_TOTAL_OUTPATIENT_PAYMENTS
	FROM
		OUTPATIENTCHARGES
	WHERE
		YEAR = 2013
	GROUP BY
		PROVIDER_ID
) AS O ON
	H.PROVIDER_ID = O.PROVIDER_ID
GROUP BY
	H.CITY
HAVING 
	SUM(COALESCE(I.AVG_TOTAL_INPATIENT_PAYMENTS, 0) + COALESCE(O.AVG_TOTAL_OUTPATIENT_PAYMENTS, 0)) > 50000
ORDER BY
	"COMBINED AVERAGE TOTAL PAYMENTS" DESC;

-------------------------------------------------------------------------------------------------------------------
--2d. Unique Services Code
--Write a query to extract all the numeric APC codes from the APC field for each hospital that have outpatient services in New York in 2015. Ensure that each hospital is represented by exactly one row.   
SELECT
	H.HOSPITAL_NAME AS "HOSPITAL NAME",
	ARRAY_AGG(
		DISTINCT (REGEXP_REPLACE(O.APC,'[^0-9]','','g'))::INT
		ORDER BY(REGEXP_REPLACE(O.APC,'[^0-9]','','g'))::INT
	) AS "UNIQUE NUMERIC APC CODES"
FROM
	HOSPITALS AS H
JOIN
    OUTPATIENTCHARGES AS O ON
	H.PROVIDER_ID = O.PROVIDER_ID
WHERE
	H.STATE = 'NY'
	AND O.YEAR = 2015
	AND O.APC ~ '[0-9]'
GROUP BY
	H.HOSPITAL_NAME
ORDER BY
	H.HOSPITAL_NAME;