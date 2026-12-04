-- Cumulative default rate (share of $ lent that has defaulted) by vintage and months on book.
-- A vintage only gets a value at month m if every loan in it has been on book for m months.
CREATE OR REPLACE TABLE vintage_curves AS
WITH mobs AS (SELECT range AS mob FROM range(3, 61, 3)),
vint AS (
    SELECT vintage, term, MIN(months_on_book) AS min_age, SUM(funded_amnt) AS lent, COUNT(*) AS loans
    FROM loan_base GROUP BY vintage, term
)
SELECT v.vintage, v.term, m.mob, v.loans,
       SUM(CASE WHEN b.default_mob <= m.mob THEN b.funded_amnt ELSE 0 END) / v.lent AS cum_default_rate
FROM vint v
JOIN mobs m ON m.mob <= v.min_age AND m.mob <= v.term
JOIN loan_base b ON b.vintage = v.vintage AND b.term = v.term
GROUP BY v.vintage, v.term, m.mob, v.loans, v.lent;
