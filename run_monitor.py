"""Builds the monitoring tables in DuckDB with SQL, then renders charts and an HTML dashboard.

Usage:  python run_monitor.py data/lc_all.parquet
"""
import base64, sys
from pathlib import Path
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
OUT = ROOT / "outputs"; OUT.mkdir(exist_ok=True)
src = sys.argv[1] if len(sys.argv) > 1 else "data/lc_all.parquet"

con = duckdb.connect(str(OUT / "monitor.duckdb"))
con.execute(f"CREATE OR REPLACE TABLE raw_loans AS SELECT * FROM read_parquet('{src}')")
for f in sorted((ROOT / "sql").glob("*.sql")):
    con.execute(f.read_text())
for t in ["vintage_curves", "delinquency_snapshot", "actual_vs_expected"]:
    con.execute(f"COPY {t} TO '{OUT / (t + '.csv')}' (HEADER)")

# ---------- headline numbers
book = con.execute("""
    SELECT COUNT(*) loans, SUM(funded_amnt) lent,
           SUM(CASE WHEN status_bucket NOT IN ('Paid off','Defaulted') THEN out_prncp END) live_bal,
           SUM(CASE WHEN status_bucket NOT IN ('Paid off','Defaulted') THEN 1 END) live_loans
    FROM loan_base""").fetchone()
arrears = con.execute("""
    SELECT SUM(CASE WHEN status_bucket IN ('1-15 DPD','16-30 DPD','31-120 DPD') THEN out_prncp END)/SUM(out_prncp),
           SUM(CASE WHEN status_bucket='31-120 DPD' THEN out_prncp END)/SUM(out_prncp)
    FROM loan_base WHERE status_bucket NOT IN ('Paid off','Defaulted') AND out_prncp>0""").fetchone()

# ---------- chart 1: vintage curves (36-month loans, yearly Q1 vintages)
vc = con.execute("""SELECT vintage, mob, cum_default_rate FROM vintage_curves
                    WHERE term=36 AND vintage LIKE '%-Q1' AND vintage >= '2009' ORDER BY vintage, mob""").df()
fig, ax = plt.subplots(figsize=(7, 4))
for v, g in vc.groupby("vintage"):
    ax.plot(g.mob, g.cum_default_rate * 100, marker=".", label=v)
ax.set(title="Vintage curves: cumulative default rate (36-month loans)", xlabel="Months on book", ylabel="% of $ lent defaulted")
ax.legend(fontsize=8, ncol=2); plt.tight_layout(); plt.savefig(OUT / "vintage_curves.png", dpi=130); plt.close()

# ---------- chart 2: arrears by grade on the live book
dq = con.execute("""SELECT grade, SUM(arrears_rate*live_balance)/SUM(live_balance) arrears,
                           SUM(dpd30_plus_rate*live_balance)/SUM(live_balance) dpd30
                    FROM delinquency_snapshot GROUP BY grade ORDER BY grade""").df()
fig, ax = plt.subplots(figsize=(6, 4))
ax.bar(dq.grade, dq.arrears * 100, label="Any arrears (1+ DPD)")
ax.bar(dq.grade, dq.dpd30 * 100, label="30+ DPD")
ax.set(title="Live book arrears by grade (Nov 2017, balance-weighted)", ylabel="% of live balance"); ax.legend()
plt.tight_layout(); plt.savefig(OUT / "arrears_by_grade.png", dpi=130); plt.close()

# ---------- chart 3: actual vs expected heatmap at 12 months on book
ave = con.execute("""SELECT year(strptime(substr(vintage,1,4),'%Y')) yr, grade,
                            SUM(actual_rate)/SUM(expected_rate) ratio
                     FROM actual_vs_expected WHERE mob=12 GROUP BY yr, grade ORDER BY yr, grade""").df()
piv = ave.pivot(index="yr", columns="grade", values="ratio")
fig, ax = plt.subplots(figsize=(7, 3))
im = ax.imshow(piv.values, cmap="RdYlGn_r", vmin=0.6, vmax=1.6, aspect="auto")
ax.set_xticks(range(len(piv.columns)), piv.columns); ax.set_yticks(range(len(piv.index)), piv.index)
for i in range(piv.shape[0]):
    for j in range(piv.shape[1]):
        val = piv.values[i, j]
        if val == val: ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=8)
ax.set_title("Actual / expected default rate at 12 months on book (1.00 = in line)")
plt.colorbar(im, ax=ax); plt.tight_layout(); plt.savefig(OUT / "actual_vs_expected.png", dpi=130); plt.close()

flags = con.execute("""SELECT rag_flag, COUNT(*) n FROM actual_vs_expected GROUP BY rag_flag ORDER BY rag_flag""").df()
reds = con.execute("""SELECT vintage, grade, mob, round(actual_to_expected,2) ratio FROM actual_vs_expected
                      WHERE rag_flag='RED' ORDER BY actual_to_expected DESC LIMIT 10""").df()

# ---------- HTML dashboard
img = lambda p: base64.b64encode((OUT / p).read_bytes()).decode()
html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Lending Portfolio Monitor</title>
<style>body{{font-family:Arial,sans-serif;max-width:1100px;margin:24px auto;color:#222}}
.kpis{{display:flex;gap:16px}}.k{{flex:1;border:1px solid #ddd;border-radius:8px;padding:12px}}
.k b{{font-size:22px;display:block}}img{{max-width:100%}}table{{border-collapse:collapse}}td,th{{border:1px solid #ddd;padding:4px 8px}}</style></head>
<body><h1>Lending Portfolio Monitor</h1><p>LendingClub book, snapshot Nov 2017. Built with DuckDB SQL.</p>
<div class="kpis"><div class="k">Loans written<b>{book[0]:,}</b></div><div class="k">Amount lent<b>${book[1]/1e9:,.1f}bn</b></div>
<div class="k">Live balance<b>${book[2]/1e9:,.1f}bn</b></div><div class="k">Live arrears (1+ DPD)<b>{arrears[0]*100:.1f}%</b></div>
<div class="k">30+ DPD<b>{arrears[1]*100:.1f}%</b></div></div>
<h2>Vintage curves</h2><img src="data:image/png;base64,{img('vintage_curves.png')}">
<h2>Actual vs expected</h2><img src="data:image/png;base64,{img('actual_vs_expected.png')}">
<h3>Largest RED flags</h3>{reds.to_html(index=False)}
<h2>Arrears by grade</h2><img src="data:image/png;base64,{img('arrears_by_grade.png')}">
</body></html>"""
(OUT / "dashboard.html").write_text(html)

print("book", book, "arrears", arrears)
print(flags.to_string()); print(reds.to_string()); print(piv.round(2).to_string()); print(dq.to_string())
print(vc.pivot(index="mob", columns="vintage", values="cum_default_rate").round(3).loc[[12, 24, 36]].to_string())
