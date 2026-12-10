# TastyBites: product pricing and profitability

A food delivery app selling beverages, snacks and meals across several cities. Some best-sellers earn very little, and discounts may be eating into margins. This case study finds the top products and categories by revenue and profit, measures the cost of discounts, identifies high-selling low-profit items, tests which products can take a price rise, and suggests bundles and promotions.

- **Dashboards:** https://case-studies.onrender.com/tastybites
- **Report:** [report/TastyBites_Pricing_Profitability_Report.pdf](report/TastyBites_Pricing_Profitability_Report.pdf)

| Path | Contents |
|---|---|
| `data/tastybites_orders.csv` | 107,276 order lines, 73,109 orders, Dec 2024 – Nov 2026 (synthetic) |
| `data/generate_dataset.py` | Script that created the dataset (includes a Dec 2025 price revision used as a price test) |
| `data.py` | Cleaning (category labels, blank discounts), derived fields, KPIs and filter helpers |
| `helpers.py` | Chart wrapper, colours and the price-sensitivity table |
| `shell.py` | Sidebar, filters and report-level filter callbacks |
| `pages/` | Overview, Product profitability, High sellers low profit, Discount impact, Price sensitivity (with what-if), Bundles & promotions, Dataset, Data & assumptions |
| `report/build_report.py` | Builds the PDF report (run from the repo root) |

Assumptions: profit = revenue − cost (no delivery costs); discounts are capped at 25% by policy; customers are sensitive to price changes above 10%.
