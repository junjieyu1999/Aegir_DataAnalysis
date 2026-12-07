"""Loads the anonymised CSVs into aegir.db using sql/schema.sql."""
import sqlite3, csv, pathlib
root = pathlib.Path(__file__).resolve().parent.parent
db = root / "aegir.db"
if db.exists(): db.unlink()
con = sqlite3.connect(db)
con.executescript((root / "sql" / "schema.sql").read_text())

def load(table, cols, conv=None):
    with open(root / "data" / f"{table}.csv", newline="", encoding="utf-8") as f:
        rows = []
        for r in csv.DictReader(f):
            vals = [r[c] if r[c] != "" else None for c in cols]
            rows.append(vals)
    con.executemany(f"INSERT INTO {table} ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})", rows)

load("members", ["member_id","member_group","age_band","first_paid_month","last_paid_month",
                 "months_paid","status_sep26","exit_noted","family_size"])
# family_size arrives as e.g. '2.0'; store as integer
con.execute("UPDATE members SET family_size = CAST(family_size AS INTEGER) WHERE family_size IS NOT NULL")
load("member_months", ["member_id","month"])
load("cash_monthly", ["month","direction","category","amount_sgd"])
con.commit()
for t in ("members","member_months","cash_monthly"):
    print(t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
