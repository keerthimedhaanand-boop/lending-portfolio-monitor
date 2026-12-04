"""Root-cause analysis: why did 12-month defaults rise from the 2014 to the 2016 vintages?
Run after run_monitor.py (uses outputs/monitor.duckdb)."""
from pathlib import Path
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent; OUT = ROOT / "outputs"
con = duckdb.connect(str(OUT / "monitor.duckdb"))
con.execute((ROOT / "sql" / "05_root_cause.sql").read_text())
rc = con.execute("SELECT * FROM root_cause").df()
rc.to_csv(OUT / "root_cause.csv", index=False)
tot_2014 = (rc.share_2014 * rc.dr12_2014).sum(); tot_2016 = (rc.share_2016 * rc.dr12_2016).sum()
mix, rate = rc.mix_effect.sum(), rc.rate_effect.sum()

fig, ax = plt.subplots(figsize=(7, 4))
labels = ["2014 vintages", "Mix: shift\nbetween grades", "Rate: worse within\nevery grade", "2016 vintages"]
vals = [tot_2014, mix, rate, tot_2016]; bottoms = [0, tot_2014, tot_2014 + mix, 0]
cols = ["grey", "tab:orange", "tab:red", "grey"]
ax.bar(labels, [v * 100 for v in vals], bottom=[b * 100 for b in bottoms], color=cols)
for i, (v, b) in enumerate(zip(vals, bottoms)):
    ax.text(i, (b + v) * 100 + 0.05, f"{v*100:+.2f}" if i in (1, 2) else f"{v*100:.2f}%", ha="center")
ax.set(title="What drove the rise in 12-month default rate (36-month loans)", ylabel="% of $ lent defaulted by month 12")
plt.tight_layout(); plt.savefig(OUT / "root_cause.png", dpi=130); plt.close()
print(rc.round(4).to_string())
print(f"2014 {tot_2014:.4f} 2016 {tot_2016:.4f} change {tot_2016-tot_2014:.4f} mix {mix:.4f} rate {rate:.4f} rate_share {rate/(mix+rate):.2f}")
