"""Builds dashboard/index.html (and a copy in docs/ for GitHub Pages): one self-contained file with the anonymised data embedded."""
import json, pathlib
import pandas as pd

root = pathlib.Path(__file__).resolve().parent.parent
members = pd.read_csv(root / "data" / "members.csv", parse_dates=["first_paid_month", "last_paid_month"])
mm = pd.read_csv(root / "data" / "member_months.csv", parse_dates=["month"])
cash = pd.read_csv(root / "data" / "cash_monthly.csv")

months = pd.date_range("2023-01-01", "2026-09-01", freq="MS")
idx = {m: i for i, m in enumerate(months)}
AGES = ["Under 10", "10-12", "13-15", "16-18", "19+", "Unknown"]
STATUS = {"Stopped": 0, "Paying Sep-26": 1, "Never paid": 2}
paid = {mid: set(g.month) for mid, g in mm.groupby("member_id")}

rows = []
for r in members.itertuples():
    bits = "".join("1" if m in paid.get(r.member_id, set()) else "0" for m in months)
    first = None if pd.isna(r.first_paid_month) else idx[r.first_paid_month]
    last = None if pd.isna(r.last_paid_month) else idx[r.last_paid_month]
    fam = None if pd.isna(r.family_size) else int(r.family_size)
    rows.append([r.member_id, AGES.index(r.age_band), first, last, int(r.months_paid), STATUS[r.status_sep26], fam, bits])

def short(name): return name.replace(" (jackets/trunks/shirts)", "").replace(" (parent payments)", "")
tot = cash.groupby(["direction", "category"]).amount_sgd.sum().round(0)
cash_out = {d: sorted([[short(c), float(v)] for (dd, c), v in tot.items() if dd == d], key=lambda x: -x[1]) for d in ("in", "out")}

# scenario parameters, same definitions as the notebook
stop = {}
for r in members.itertuples():
    if not pd.isna(r.last_paid_month) and r.last_paid_month < pd.Timestamp("2026-09-01"):
        i = idx[r.last_paid_month] + 1
        stop[i] = stop.get(i, 0) + 1
paying = [sum(1 for m in paid.values() if mo in m) for mo in months]
def churn(a, b): return sum(stop.get(i, 0) for i in range(a, b + 1)) / sum(paying[i - 1] for i in range(a, b + 1))
new_2026 = sum(1 for r in members.itertuples() if not pd.isna(r.first_paid_month) and idx[r.first_paid_month] >= 36)
params = {"churn2026": churn(36, 44), "churn2425": churn(12, 35), "joins2026": new_2026 / 9}

data = {"months": [m.strftime("%b-%y") for m in months], "members": rows, "cash": cash_out, "params": params}
html = (root / "dashboard" / "template.html").read_text(encoding="utf-8").replace("__DATA__", json.dumps(data, separators=(",", ":")))
(root / "dashboard" / "index.html").write_text(html, encoding="utf-8")
(root / "docs" / "index.html").write_text(html, encoding="utf-8")   # GitHub Pages serves the /docs folder
print("wrote dashboard/index.html", len(html) // 1024, "KB", {k: round(v, 4) for k, v in params.items()})
