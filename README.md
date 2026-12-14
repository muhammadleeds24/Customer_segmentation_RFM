# Customer Segmentation with RFM

Segmenting the customers of a UK online gift retailer by **Recency, Frequency and Monetary value** in SQL, checking the segments with **K-Means clustering**, measuring **cohort retention**, and turning it all into a marketing playbook and an interactive dashboard.

## Business problem

Not all customers are equally valuable, and treating them all the same wastes marketing budget. The business wants to know:
- Who are the most valuable customers, and how much do they matter?
- Who used to buy often but is slipping away?
- Where in the customer lifecycle are customers lost?
- What should marketing do for each group?

## Data

[Online Retail II](https://archive.ics.uci.edu/dataset/502/online+retail+ii) (UCI Machine Learning Repository): 1,067,371 transaction lines from a UK online gift retailer, Dec 2009 – Dec 2011, covering invoice, product, quantity, price, customer and country.

After cleaning in SQL: **767,351 lines · 5,838 customers · 36,267 orders · £16.3m revenue.**

## Key findings

| Finding | Detail |
|---|---|
| Revenue is highly concentrated | Top 20% of customers = **76.6%** of revenue |
| Champions are the business | **24%** of customers bring in **70%** of revenue (avg spend £8,197, 16 orders) |
| A valuable group is slipping away | **At risk:** 697 customers (12%) worth 8% of revenue who averaged 5.5 orders but haven't bought for about a year |
| The second order is the biggest leak | 28% of customers buy only once; only about **1 in 5** new customers order again the next month |
| Strong seasonality | Revenue and retention peak every Sep–Nov (Christmas stock-up) |
| Mostly a UK business | UK = 84% of revenue |

| RFM segment | % customers | % revenue | Recommended action |
|---|---|---|---|
| Champions | 23.8% | 69.7% | Protect: VIP perks, early access, account manager |
| Loyal | 20.3% | 14.7% | Grow: volume discounts, cross-sell |
| At risk | 11.9% | 8.2% | Win back before the Sep–Nov season |
| Hibernating | 28.0% | 4.4% | Low-cost automated email only |
| Need attention | 7.3% | 1.4% | Re-engage with new-season products |
| Potential loyalists | 4.7% | 1.2% | Loyalty offer on the next order |
| New | 4.1% | 0.5% | Welcome series + second-order incentive |

**K-Means (k = 4, log-scaled R/F/M)** found matching natural groups: VIP (20% of customers, 73.5% of revenue), Lapsed regulars, Active regulars and Lost one-timers. This confirms the rule-based segments.

![Segments: customers vs revenue](reports/figures/03_segments_customers_vs_revenue.png)
![Cohort retention](reports/figures/10_cohort_retention.png)

## Dashboard

An interactive Streamlit app with a segment playbook, campaign-list export by segment, cohort retention and customer lookup.

```bash
streamlit run app/streamlit_app.py
```

![Dashboard](reports/dashboard/dashboard_segments.png)

## Approach

1. **SQL (SQLite)**: cleaning rules, business KPIs and RFM scoring with window functions (`CUME_DIST`, `NTILE`), in [`sql/`](sql/)
   - Removed: rows with no customer, cancellations, purchases reversed by a matching cancellation, non-product codes (postage, fees, vouchers), exact duplicates from overlapping source sheets
   - Recency and Monetary scored by quintile; Frequency by order bands, because 28% of customers have exactly one order
2. **Python**: K-Means on log-transformed, standardised R/F/M; k chosen with the elbow method and silhouette score
3. **Cohort analysis**: monthly first-purchase cohorts, tracking repeat orders
4. **Streamlit dashboard** for the marketing team

## Project structure

```
├── app/streamlit_app.py           # dashboard
├── data/
│   ├── raw/                       # downloaded data (not in git)
│   └── processed/                 # customer_segments.csv, cohort_retention.csv
├── notebooks/
│   ├── 01_sql_analysis_and_rfm.ipynb
│   └── 02_clustering_and_cohorts.ipynb
├── reports/figures, reports/dashboard
├── sql/
│   ├── 01_clean.sql
│   ├── 02_business_overview.sql
│   └── 03_rfm.sql
└── src/
    ├── get_data.py                # download + load into SQLite
    └── db.py                      # helpers to run the .sql files
```

## How to run

```bash
python -m venv .venv
.venv\Scripts\activate             # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m src.get_data             # downloads the data, builds data/retail.db (~2 min)
jupyter notebook notebooks/        # run 01 then 02
streamlit run app/streamlit_app.py
```

## Tools

SQL (SQLite, window functions) · Python · pandas · scikit-learn (K-Means) · Matplotlib · Seaborn · Plotly · Streamlit · Jupyter
