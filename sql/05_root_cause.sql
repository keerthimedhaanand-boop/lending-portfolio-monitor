-- Root cause of the rise in 12-month default rate between the 2014 and 2016 issue years (36-month loans):
-- how much came from lending more to riskier grades (mix) vs worse performance within each grade (rate).
CREATE OR REPLACE TABLE root_cause AS
WITH g AS (
    SELECT year(issue_d) AS yr, grade,
           SUM(funded_amnt) AS lent,
           SUM(CASE WHEN default_mob <= 12 THEN funded_amnt ELSE 0 END) / SUM(funded_amnt) AS dr12
    FROM loan_base
    WHERE term = 36 AND year(issue_d) IN (2014, 2016)
    GROUP BY 1, 2
),
w AS (SELECT yr, grade, dr12, lent / SUM(lent) OVER (PARTITION BY yr) AS share FROM g),
p AS (
    SELECT a.grade,
           a.share AS share_2014, b.share AS share_2016,
           a.dr12  AS dr12_2014,  b.dr12  AS dr12_2016
    FROM w a JOIN w b ON a.grade = b.grade AND a.yr = 2014 AND b.yr = 2016
)
SELECT grade, share_2014, share_2016, dr12_2014, dr12_2016,
       (share_2016 - share_2014) * (dr12_2014 + dr12_2016) / 2 AS mix_effect,
       (dr12_2016 - dr12_2014) * (share_2014 + share_2016) / 2 AS rate_effect
FROM p ORDER BY grade;
