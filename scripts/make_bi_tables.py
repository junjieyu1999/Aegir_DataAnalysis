"""Exports tidy, pre-aggregated tables from aegir.db for Looker Studio, Power BI or Tableau.
Cohort logic is awkward to rebuild inside a BI tool, so it is done once here in SQL."""
import sqlite3, pathlib, csv
root = pathlib.Path(__file__).resolve().parent.parent
con = sqlite3.connect(root / "aegir.db")
out = root / "data" / "bi"

def dump(name, sql):
    cur = con.execute(sql)
    rows = cur.fetchall()
    with open(out / f"{name}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow([d[0] for d in cur.description]); w.writerows(rows)
    print(f"{name}.csv  {len(rows)} rows")

# one row per month, with a real date column for BI time axes
dump("monthly_summary", """
WITH active AS (SELECT month, COUNT(*) AS paying FROM member_months WHERE month <= '2026-09-01' GROUP BY month),
joined AS (SELECT first_paid_month AS month, COUNT(*) AS new_members FROM members WHERE first_paid_month > '2023-01-01' GROUP BY 1),
stopped AS (SELECT date(last_paid_month, '+1 month') AS month, COUNT(*) AS stopped_members FROM members WHERE last_paid_month < '2026-09-01' GROUP BY 1)
SELECT a.month,
       a.paying AS paying_members,
       COALESCE(j.new_members, 0) AS new_members,
       COALESCE(s.stopped_members, 0) AS stopped_members,
       COALESCE(j.new_members, 0) - COALESCE(s.stopped_members, 0) AS net_change,
       p.paying AS paying_previous_month
FROM active a
LEFT JOIN active p ON p.month = date(a.month, '-1 month')
LEFT JOIN joined j ON j.month = a.month
LEFT JOIN stopped s ON s.month = a.month
ORDER BY a.month""")

# retention counts by join year, age band and k: a BI tool sums kept / measurable for any filter combination
dump("retention_cohort", """
WITH ks(k) AS (VALUES (3), (6), (12), (24))
SELECT CAST(strftime('%Y', first_paid_month) AS INTEGER) AS join_year,
       age_band,
       k AS months_after_joining,
       COUNT(*) AS measurable_members,
       SUM(CASE WHEN last_paid_month >= date(first_paid_month, '+' || k || ' months') THEN 1 ELSE 0 END) AS still_paying
FROM ks
JOIN members ON first_paid_month >= '2023-02-01'
            AND date(first_paid_month, '+' || k || ' months') <= '2026-09-01'
GROUP BY join_year, age_band, k
ORDER BY join_year, age_band, k""")

dump("tenure_of_leavers", """
SELECT age_band,
       CASE WHEN months_paid <= 3 THEN '1-3' WHEN months_paid <= 6 THEN '4-6' WHEN months_paid <= 12 THEN '7-12'
            WHEN months_paid <= 24 THEN '13-24' ELSE 'Over 24' END AS tenure_band,
       COUNT(*) AS members_who_left
FROM members WHERE status_sep26 = 'Stopped' AND first_paid_month >= '2023-02-01'
GROUP BY age_band, tenure_band""")

dump("seasonality", """
SELECT age_band, CAST(strftime('%m', first_paid_month) AS INTEGER) AS calendar_month, 'Join' AS event, COUNT(*) AS members
FROM members WHERE first_paid_month >= '2023-02-01' GROUP BY 1, 2
UNION ALL
SELECT age_band, CAST(strftime('%m', date(last_paid_month, '+1 month')) AS INTEGER), 'Exit', COUNT(*)
FROM members WHERE last_paid_month < '2026-09-01' GROUP BY 1, 2
ORDER BY 3, 1, 2""")
