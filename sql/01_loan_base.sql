-- One row per loan with the fields monitoring needs. Snapshot = Nov 2017 (latest payment month in the data).
CREATE OR REPLACE TABLE loan_base AS
SELECT
    id,
    term,
    grade,
    funded_amnt,
    out_prncp,
    int_rate,
    issue_d,
    strftime(issue_d, '%Y') || '-Q' || CAST(quarter(issue_d) AS VARCHAR)            AS vintage,
    date_diff('month', issue_d, DATE '2017-11-01')                                 AS months_on_book,
    CASE
        WHEN loan_status LIKE '%Charged Off%' OR loan_status = 'Default' THEN 'Defaulted'
        WHEN loan_status LIKE '%Fully Paid%'                             THEN 'Paid off'
        WHEN loan_status = 'Late (31-120 days)'                          THEN '31-120 DPD'
        WHEN loan_status = 'Late (16-30 days)'                           THEN '16-30 DPD'
        WHEN loan_status = 'In Grace Period'                             THEN '1-15 DPD'
        ELSE 'Up to date'
    END                                                                            AS status_bucket,
    -- month of default is approximated by the month of the last payment received
    CASE WHEN loan_status LIKE '%Charged Off%' OR loan_status = 'Default'
         THEN greatest(1, date_diff('month', issue_d, coalesce(last_pymnt_d, issue_d)))
    END                                                                            AS default_mob
FROM raw_loans
WHERE loan_status <> 'Issued';
