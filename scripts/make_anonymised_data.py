"""Builds the anonymised tables in ../data from the private source files.

The private inputs (the fees sheet with names, parent phone numbers and dates of
birth, and the bank statements) are NOT in this repository. The script is included
so the cleaning steps can be reviewed. Everything it writes has member IDs only.
"""
import csv, re, sys
from collections import defaultdict
import pandas as pd

WORKBOOK = sys.argv[1]   # Aegir_Analysis_Starter.xlsx (anonymised working file)
FEES_CSV = sys.argv[2]   # private fees sheet (names, parent HP, DOB)
OUT = sys.argv[3]        # ../data

xl = pd.ExcelFile(WORKBOOK)
mem = pd.read_excel(xl, "Members").iloc[1:].reset_index(drop=True)
mat = pd.read_excel(xl, "Matrix", header=None)
months = list(mat.iloc[0, 1:])                      # 'Jan-23' ... 'Sep-26'
paid = mat.iloc[2:, :].reset_index(drop=True)

# family size = number of members who share a parent phone number
rows = list(csv.reader(open(FEES_CSV, encoding="utf-8")))
hp_by_row = {i + 1: r[1].strip() for i, r in enumerate(rows)}   # sheet row number -> HP
fam = defaultdict(set)
member_hp = {}
for _, m in mem.iterrows():
    src = [int(x) for x in str(m["Source row(s) in your fees sheet"]).replace(" ", "").replace(";", ",").split(",") if x]
    hp = next((hp_by_row[s] for s in src if hp_by_row.get(s)), "")
    member_hp[m["Member ID"]] = hp
    if hp:
        fam[hp].add(m["Member ID"])

# ---- members.csv
out = pd.DataFrame({
    "member_id": mem["Member ID"],
    "member_group": mem["Group"],
    "age_band": mem["Age band (at Sep-26)"],
    "first_paid_month": pd.to_datetime(mem["First paid month"], format="%b-%y").dt.strftime("%Y-%m-01"),
    "last_paid_month": pd.to_datetime(mem["Last paid month"], format="%b-%y").dt.strftime("%Y-%m-01"),
    "months_paid": mem["Months paid"],
    "status_sep26": mem["Status at Sep-26"],
    "exit_noted": mem["Exit noted in your sheet"].fillna(""),
    "family_size": [len(fam[member_hp[i]]) if member_hp[i] else "" for i in mem["Member ID"]],
})
out.to_csv(f"{OUT}/members.csv", index=False)

# ---- member_months.csv (one row per member per month paid)
recs = []
for _, r in paid.iterrows():
    for j, mo in enumerate(months, start=1):
        if r[j] == 1:
            recs.append((r[0], pd.to_datetime(mo, format="%b-%y").strftime("%Y-%m-01")))
pd.DataFrame(recs, columns=["member_id", "month"]).to_csv(f"{OUT}/member_months.csv", index=False)

# ---- cash_monthly.csv (category totals only; no payer names)
tx = pd.read_excel(xl, "Transactions", header=3)
tx = tx.dropna(subset=["Category"])
tx["category"] = tx["Category"].str.replace(r"^Other income \(.*\)$", "Other income", regex=True)   # drop the payer code
tx["month"] = pd.to_datetime("2026-" + tx["Statement month"], format="%Y-%b").dt.strftime("%Y-%m-01")
cash = (tx.groupby(["month", "Direction", "category"])["Amount (S$)"].sum().round(2).reset_index())
cash.columns = ["month", "direction", "category", "amount_sgd"]
cash.to_csv(f"{OUT}/cash_monthly.csv", index=False)
print("members", len(out), "member_months", len(recs), "cash rows", len(cash))
