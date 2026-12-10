# ToyJoy: seasonal inventory management

A toy seller with five retail stores and an online shop. After the last holiday season it had excess stock of some toys while others kept running out. This case study finds the overstocked and stockout-prone products, measures lost sales and holding cost, maps seasonal demand, forecasts the next 6 months and tests a forecast-based reorder policy.

- **Dashboards:** https://case-studies.onrender.com/toyjoy
- **Report:** [report/ToyJoy_Seasonal_Inventory_Report.pdf](report/ToyJoy_Seasonal_Inventory_Report.pdf)

| Path | Contents |
|---|---|
| `data/toyjoy_inventory.csv` | Weekly sales and stock: 32 toys × 6 locations × 157 weeks, Dec 2023 – Nov 2026 (synthetic) |
| `data/generate_dataset.py` | Script that created the dataset (demand by season and trend, current reorder rule) |
| `data.py` | Cleaning (duplicates, category labels, blank stock counts), KPIs, lost sales, seasonal forecast, backtest, reorder-policy simulation |
| `helpers.py` | Chart wrapper and colours |
| `shell.py` | Sidebar, filters and report-level filter callbacks |
| `pages/` | Overview, Excess inventory, Stockouts & lost sales, Seasonal demand, Demand forecast, Reorder policy, Products & stores, Dataset, Data & assumptions |
| `report/build_report.py` | Builds the PDF report (run from the repo root) |

Assumptions: 2-week supplier lead time with weekly review; holding cost 25% of stock value a year; warehouse capacity per location is listed on the Data & assumptions page.
