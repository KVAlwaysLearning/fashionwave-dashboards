# FashionWave: retail sales analysis

A 50-store fashion retailer (India) with flat weekend sales. This case study answers which categories drive revenue and profit, how weekends compare with weekdays, how discounts affect margin, which stores underperform and how to segment customers.

- **Dashboards:** https://case-studies.onrender.com/fashionwave
- **Report:** [report/FashionWave_Sales_Analysis_Report.pdf](report/FashionWave_Sales_Analysis_Report.pdf)

| Path | Contents |
|---|---|
| `data/fashionwave_sales.csv` | 97,833 order lines, Dec 2024 – Nov 2026 (synthetic) |
| `data/generate_dataset.py` | Script that created the dataset |
| `data.py` | Cleaning, derived fields, KPIs and filter helpers |
| `shell.py` | Sidebar, filters and report-level filter callbacks |
| `pages/` | Overview, Categories & products, Weekend vs weekday, Discount impact, Store performance, Customer segments, Dataset, Data & assumptions |
| `report/build_report.py` | Builds the PDF report (run from the repo root) |
