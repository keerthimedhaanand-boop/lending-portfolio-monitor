-- Arrears on the live book at the snapshot, balance-weighted, by issue year and grade.
CREATE OR REPLACE TABLE delinquency_snapshot AS
SELECT
    year(issue_d)                                                                      AS issue_year,
    grade,
    COUNT(*)                                                                           AS live_loans,
    SUM(out_prncp)                                                                     AS live_balance,
    SUM(CASE WHEN status_bucket IN ('1-15 DPD','16-30 DPD','31-120 DPD') THEN out_prncp ELSE 0 END)
        / SUM(out_prncp)                                                               AS arrears_rate,
    SUM(CASE WHEN status_bucket = '31-120 DPD' THEN out_prncp ELSE 0 END) / SUM(out_prncp) AS dpd30_plus_rate
FROM loan_base
WHERE status_bucket NOT IN ('Paid off', 'Defaulted') AND out_prncp > 0
GROUP BY issue_year, grade;
