-- Aegir Waterpolo retention analysis: SQL queries (SQLite 3.25+)
-- Definitions
--   Paid month  : a month marked as paid on the fees sheet.
--   New         : the first paid month.
--   Stopped     : the month after a member's last paid month (so pauses are not exits).
--   Cut-off     : Sep-26. Oct-26 on the source sheet was only partly filled in, so it is excluded.

-- Q1. Paying members, new and stopped, by month
WITH months AS (
    SELECT DISTINCT month FROM member_months WHERE month <= '2026-09-01'
),
active AS (
    SELECT month, COUNT(*) AS paying FROM member_months WHERE month <= '2026-09-01' GROUP BY month
),
joined AS (
    SELECT first_paid_month AS month, COUNT(*) AS new_members
    FROM members WHERE first_paid_month > '2023-01-01' GROUP BY first_paid_month
),
stopped AS (
    SELECT date(last_paid_month, '+1 month') AS month, COUNT(*) AS stopped_members
    FROM members WHERE last_paid_month < '2026-09-01' GROUP BY 1
)
SELECT m.month,
       a.paying,
       COALESCE(j.new_members, 0)      AS new_members,
       COALESCE(s.stopped_members, 0)  AS stopped_members,
       COALESCE(j.new_members, 0) - COALESCE(s.stopped_members, 0) AS net_change
FROM months m
JOIN active a USING (month)
LEFT JOIN joined j USING (month)
LEFT JOIN stopped s USING (month)
ORDER BY m.month;

-- Q2. Retention after joining: share still paying k months after the first payment
-- Only members who joined from Feb-23 and are old enough to be measured at Sep-26 are counted.
WITH ks(k) AS (VALUES (3), (6), (12), (24)),
joiners AS (
    SELECT member_id, first_paid_month, last_paid_month
    FROM members
    WHERE first_paid_month >= '2023-02-01'
)
SELECT k,
       COUNT(*)                                                           AS measurable_joiners,
       SUM(CASE WHEN last_paid_month >= date(first_paid_month, '+' || k || ' months') THEN 1 ELSE 0 END) AS still_paying,
       ROUND(100.0 * SUM(CASE WHEN last_paid_month >= date(first_paid_month, '+' || k || ' months') THEN 1 ELSE 0 END) / COUNT(*), 1) AS retention_pct
FROM ks
JOIN joiners ON date(first_paid_month, '+' || k || ' months') <= '2026-09-01'
GROUP BY k
ORDER BY k;

-- Q3. 12-month retention by joining year
SELECT strftime('%Y', first_paid_month) AS join_year,
       COUNT(*) AS measurable_joiners,
       SUM(last_paid_month >= date(first_paid_month, '+12 months')) AS still_paying_at_12m,
       ROUND(100.0 * SUM(last_paid_month >= date(first_paid_month, '+12 months')) / COUNT(*), 1) AS retention_pct
FROM members
WHERE first_paid_month >= '2023-02-01'
  AND date(first_paid_month, '+12 months') <= '2026-09-01'
GROUP BY join_year
ORDER BY join_year;

-- Q4. How long members stayed before stopping (tenure bands, members who have left)
SELECT CASE WHEN months_paid <= 3  THEN '1. 1-3 months'
            WHEN months_paid <= 6  THEN '2. 4-6 months'
            WHEN months_paid <= 12 THEN '3. 7-12 months'
            WHEN months_paid <= 24 THEN '4. 13-24 months'
            ELSE '5. Over 24 months' END AS tenure_band,
       COUNT(*) AS members_who_left,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM members
WHERE status_sep26 = 'Stopped' AND first_paid_month >= '2023-02-01'
GROUP BY tenure_band
ORDER BY tenure_band;

-- Q5. Seasonality: joins and exits by calendar month (all years)
WITH j AS (
    SELECT CAST(strftime('%m', first_paid_month) AS INTEGER) AS mon, COUNT(*) AS joins
    FROM members WHERE first_paid_month >= '2023-02-01' GROUP BY mon
),
s AS (
    SELECT CAST(strftime('%m', date(last_paid_month, '+1 month')) AS INTEGER) AS mon, COUNT(*) AS exits
    FROM members WHERE last_paid_month < '2026-09-01' GROUP BY mon
)
SELECT j.mon AS month_number, j.joins, COALESCE(s.exits, 0) AS exits
FROM j LEFT JOIN s USING (mon)
ORDER BY j.mon;

-- Q6. 12-month retention by age band
SELECT age_band,
       COUNT(*) AS measurable_joiners,
       ROUND(100.0 * SUM(last_paid_month >= date(first_paid_month, '+12 months')) / COUNT(*), 1) AS retention_12m_pct
FROM members
WHERE first_paid_month >= '2023-02-01'
  AND date(first_paid_month, '+12 months') <= '2026-09-01'
GROUP BY age_band
ORDER BY age_band;

-- Q7. 12-month retention: siblings vs single-child families
SELECT CASE WHEN family_size IS NULL THEN 'Unknown'
            WHEN family_size = 1 THEN 'One member in family'
            ELSE 'Two or more members' END AS family_type,
       COUNT(*) AS measurable_joiners,
       ROUND(100.0 * SUM(last_paid_month >= date(first_paid_month, '+12 months')) / COUNT(*), 1) AS retention_12m_pct
FROM members
WHERE first_paid_month >= '2023-02-01'
  AND date(first_paid_month, '+12 months') <= '2026-09-01'
GROUP BY family_type
ORDER BY family_type;

-- Q8. Monthly churn rate: members who stopped divided by members paying the month before
WITH active AS (
    SELECT month, COUNT(*) AS paying FROM member_months WHERE month <= '2026-09-01' GROUP BY month
),
stopped AS (
    SELECT date(last_paid_month, '+1 month') AS month, COUNT(*) AS stopped_members
    FROM members WHERE last_paid_month < '2026-09-01' GROUP BY 1
)
SELECT strftime('%Y', a.month) AS year,
       SUM(COALESCE(s.stopped_members, 0)) AS stopped,
       SUM(p.paying) AS member_months_at_risk,
       ROUND(100.0 * SUM(COALESCE(s.stopped_members, 0)) / SUM(p.paying), 2) AS avg_monthly_churn_pct
FROM active a
JOIN active p ON p.month = date(a.month, '-1 month')
LEFT JOIN stopped s ON s.month = a.month
GROUP BY year
ORDER BY year;

-- Q9. Cash flow by category, May-Oct 2026 (cash basis)
SELECT direction, category, ROUND(SUM(amount_sgd), 2) AS total_sgd
FROM cash_monthly
GROUP BY direction, category
ORDER BY direction DESC, total_sgd DESC;

-- Q10. Net cash flow by month, with and without the overseas trip
SELECT month,
       ROUND(SUM(CASE WHEN direction = 'in' THEN amount_sgd ELSE -amount_sgd END), 2) AS net_cash_sgd,
       ROUND(SUM(CASE WHEN category LIKE 'Overseas trip%' THEN 0
                      WHEN direction = 'in' THEN amount_sgd ELSE -amount_sgd END), 2) AS net_cash_excl_trip_sgd
FROM cash_monthly
GROUP BY month
ORDER BY month;
