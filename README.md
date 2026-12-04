# lending-portfolio-monitor

**SQL monitoring for an unsecured lending book: vintage curves, live arrears, and actual-vs-expected loss
with RAG alerts. Built in DuckDB on 1.65 million real LendingClub loans ($24.2bn lent, 2007–2017).**

The question a credit team asks every week: *are the loans we wrote recently performing the way we expected,
and which segments need a strategy change?*

## Headline findings (snapshot Nov 2017)

| Metric | Value |
|---|---|
| Loans written | 1,646,238 |
| Amount lent | $24.2bn |
| Live book | 885,221 loans, $9.1bn balance |
| Live arrears (1+ days past due) | 5.5% of balance |
| 30+ days past due | 3.0% of balance |

1. **The 2015–2016 vintages are running well above expectations.** Against the 2012–2013 benchmark, 2016 grade-E
   loans had defaulted at **1.88x** the expected rate after 12 months on book, and grade D at **1.55x**.
   Grades A and B stayed at or below expected.
2. **The deterioration shows in the vintage curves:** 5.9% of the 2016-Q1 vintage had defaulted by month 12,
   compared with 4.0% for 2013-Q1; by month 24, 2015-Q1 reached 11.2% vs 9.3% for 2013-Q1.
3. **Of 280 vintage × grade × month-on-book checks, 101 are RED (≥20% above expected) and 33 AMBER (≥10%).**
   They are concentrated in grades C–F from 2015 onwards, so the action would be to tighten cut-offs or
   reprice in those grades rather than across the whole book.
4. Arrears rise steadily with grade, from 1.6% of live balance in grade A to 15.3% in grade F.

5. **Root cause: the rise in early defaults came from worse performance within every grade, not from lending to
   riskier grades.** The 12-month default rate rose from 4.45% (2014 vintages) to 5.24% (2016), +0.79 points; a mix vs
   rate decomposition puts **95% of that on within-grade deterioration** (grade E: 12.7% → 17.7%) and only 5% on the
   grade mix, so the fix is to recalibrate the grades and tighten policy, not just to shift volume between grades.

![root cause](outputs/root_cause.png)
![actual vs expected](outputs/actual_vs_expected.png)
![vintage curves](outputs/vintage_curves.png)
![arrears](outputs/arrears_by_grade.png)

An HTML dashboard with KPIs, the charts and the largest RED flags is in
[`outputs/dashboard.html`](outputs/dashboard.html) (download and open in a browser).

## How it works

All of the logic is SQL, run in order by `run_monitor.py`:

| File | Table it builds |
|---|---|
| `sql/01_loan_base.sql` | `loan_base`: one row per loan with vintage, months on book, status bucket and default month |
| `sql/02_vintage_curves.sql` | `vintage_curves`: cumulative default rate by vintage and month on book, only where every loan is old enough |
| `sql/03_delinquency_snapshot.sql` | `delinquency_snapshot`: balance-weighted arrears and 30+ DPD on the live book by issue year and grade |
| `sql/05_root_cause.sql` + `root_cause.py` | `root_cause`: mix vs rate decomposition of the change in 12-month default rate, 2014 vs 2016, with a waterfall chart |
| `sql/04_actual_vs_expected.sql` | `actual_vs_expected`: each vintage's curve vs the 2012–2013 benchmark, with RAG flags |

```bash
pip install -r requirements.txt
bash scripts/get_data.sh               # downloads and converts the public data
python run_monitor.py data/lc_all.parquet
python root_cause.py
```

Outputs (CSV tables, charts, dashboard) are written to `outputs/`.

## Limitations

* The data is a single snapshot, not monthly history, so month-by-month roll rates can't be computed. The default
  month is approximated by the last payment month.
* Recent vintages are understated at their latest months on book, because loans 31–120 days past due have not yet
  been charged off.
* US peer-to-peer lending in dollars, not a UK bank book.

Companion project: [credit-strategy-npv](https://github.com/keerthimedhaanand-boop/credit-strategy-npv) (PD model,
cohort NPV, cut-off and pricing).

*Author: Keerthi Medha Anand, MSc Advanced Data Science & AI, University of Liverpool*
