# Rebuild the dashboard in Looker Studio, Power BI or Tableau

The HTML dashboard in `dashboard/` is the finished version. If a job asks for a specific BI tool, the same views can be rebuilt from the tables in `data/bi/`. The hard part (cohort retention) is already done in SQL, so the BI tool only needs to add and divide.

> I have not built the Looker Studio or Power BI report itself; these are the steps and field definitions to follow. Check each chart against the numbers in the README.

## Tables

| File | Use | Key fields |
|---|---|---|
| `monthly_summary.csv` | Membership over time, churn | `month` (date), `paying_members`, `new_members`, `stopped_members`, `net_change`, `paying_previous_month` |
| `retention_cohort.csv` | Retention after joining, by year and age band | `join_year`, `age_band`, `months_after_joining`, `measurable_members`, `still_paying` |
| `tenure_of_leavers.csv` | How long leavers stayed | `age_band`, `tenure_band`, `members_who_left` |
| `seasonality.csv` | Joins and exits by calendar month | `age_band`, `calendar_month`, `event`, `members` |
| `../cash_monthly.csv` | Cash in and out | `month`, `direction`, `category`, `amount_sgd` |

## Measures (same in every tool)

| Measure | Definition | Check value (all data) |
|---|---|---|
| Retention rate | `SUM(still_paying) / SUM(measurable_members)` | 88.8% at 3, 78.9% at 6, 56.0% at 12, 34.0% at 24 months |
| Monthly churn | `SUM(stopped_members) / SUM(paying_previous_month)` | 2026 (Jan–Sep): 8.81% |
| Paying members, latest | `paying_members` for `2026-09-01` | 38 |

Because the measures divide sums, they stay correct under any filter (age band, join year).

## Looker Studio (free)

1. Go to lookerstudio.google.com, choose **Create → Report**, and add data with the **File Upload** connector (or upload the CSVs to Google Sheets and use the **Google Sheets** connector). Add each table as its own data source.
2. For `month`, set the field type to **Date (YYYY-MM-DD)**.
3. **Scorecards:** latest `paying_members`; retention rate filtered to `months_after_joining = 12`; churn filtered to year 2026.
4. **Time series:** dimension `month`, metric `paying_members`. Add a second chart with `net_change` as columns.
5. **Retention:** bar chart, dimension `months_after_joining`, metric = calculated field `SUM(still_paying) / SUM(measurable_members)`. Add **drop-down controls** for `age_band` and `join_year`.
6. **Churn by year:** bar chart, dimension `YEAR(month)`, metric = calculated field `SUM(stopped_members) / SUM(paying_previous_month)`.
7. **Seasonality:** clustered column chart, dimension `calendar_month`, breakdown dimension `event`.
8. **Cash:** two bar charts from `cash_monthly`, filtered to `direction` = in and out.
9. **Share:** *Share → Manage access*. Share by link as **viewer** only. The data is anonymised, but confirm the club is happy for the figures to be public.

## Power BI

Load the CSVs with *Get data → Text/CSV*. Relationships are not needed; keep the tables separate. Measures:

```
Retention Rate = DIVIDE(SUM(retention_cohort[still_paying]), SUM(retention_cohort[measurable_members]))
Monthly Churn  = DIVIDE(SUM(monthly_summary[stopped_members]), SUM(monthly_summary[paying_previous_month]))
```

Use slicers on `age_band` and `join_year`.

## Tableau

Connect to the text files. Calculated fields:

```
Retention Rate = SUM([still_paying]) / SUM([measurable_members])
Monthly Churn  = SUM([stopped_members]) / SUM([paying_previous_month])
```

Add `age_band` and `join_year` as quick filters.

## What stays in the HTML dashboard

The scenario sliders (churn, joiners, target) are easiest to keep in the HTML version. In Looker Studio you can approximate them with parameters; in Power BI use a What-If parameter.
