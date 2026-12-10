# Boxify: e-commerce customer churn analysis

An online subscription-box service where churn has risen and most cancellations happen in the first 6 months. This case study finds the high-risk segments, measures how engagement relates to churn, compares the lifetime value of churned and active customers, predicts likely churners and recommends retention campaigns.

- **Dashboards:** https://case-studies.onrender.com/boxify
- **Report:** [report/Boxify_Churn_Analysis_Report.pdf](report/Boxify_Churn_Analysis_Report.pdf)

| Path | Contents |
|---|---|
| `data/boxify_customers.csv` | 12,000 subscribers, joined Dec 2023 – Nov 2026 (synthetic) |
| `data/generate_dataset.py` | Script that created the dataset |
| `data.py` | Cleaning, derived fields (tenure, bands, status), churn KPIs and filter helpers |
| `model/train_model.py` | Logistic-regression early-churn model (needs scikit-learn; run offline) |
| `model/scores.csv`, `metrics.json`, `coefficients.csv` | Model outputs read by the dashboard |
| `shell.py` | Sidebar, filters and report-level filter callbacks |
| `pages/` | Overview, Churn by segment, Engagement & churn, Lifetime value & revenue, Churn prediction, Dataset, Data & assumptions |
| `report/build_report.py` | Builds the PDF report (run from the repo root) |

To retrain the model: `pip install scikit-learn` and then `python Boxify/model/train_model.py`.
