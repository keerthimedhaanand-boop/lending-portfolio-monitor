-- Actual vs expected loss: each 36-month vintage's cumulative default rate by grade, compared with the
-- curve from the 2012-2013 benchmark vintages at the same months on book. RED / AMBER flags need action.
CREATE OR REPLACE TABLE actual_vs_expected AS
WITH by_grade AS (
    SELECT b.vintage, year(b.issue_d) AS yr, b.grade, m.mob,
           SUM(CASE WHEN b.default_mob <= m.mob THEN b.funded_amnt ELSE 0 END) / SUM(b.funded_amnt) AS cum_default_rate,
           MIN(b.months_on_book) AS min_age
    FROM loan_base b CROSS JOIN (SELECT UNNEST([6, 12, 18, 24]) AS mob) m
    WHERE b.term = 36
    GROUP BY b.vintage, yr, b.grade, m.mob
    HAVING MIN(b.months_on_book) >= m.mob
),
expected AS (
    SELECT grade, mob, AVG(cum_default_rate) AS expected_rate
    FROM by_grade WHERE yr IN (2012, 2013) GROUP BY grade, mob
)
SELECT a.vintage, a.grade, a.mob, a.cum_default_rate AS actual_rate, e.expected_rate,
       a.cum_default_rate / NULLIF(e.expected_rate, 0) AS actual_to_expected,
       CASE WHEN a.cum_default_rate / NULLIF(e.expected_rate, 0) >= 1.20 THEN 'RED'
            WHEN a.cum_default_rate / NULLIF(e.expected_rate, 0) >= 1.10 THEN 'AMBER'
            ELSE 'GREEN' END AS rag_flag
FROM by_grade a JOIN expected e USING (grade, mob)
WHERE a.yr >= 2014;
