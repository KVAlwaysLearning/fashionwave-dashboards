# GlowUp: marketing campaign ROI analysis

A beauty and skincare startup that ran social media, influencer, email and event campaigns. This case study ranks campaigns by ROI, compares channels on conversions and cost per acquisition, finds campaigns with many leads but few customers, looks at timing and product seasons, and recommends next quarter's budget allocation.

- **Dashboards:** https://case-studies.onrender.com/glowup
- **Report:** [report/GlowUp_Marketing_ROI_Report.pdf](report/GlowUp_Marketing_ROI_Report.pdf)

| Path | Contents |
|---|---|
| `data/glowup_campaigns.csv` | 127 campaigns, Dec 2025 – Nov 2026 (synthetic) |
| `data/generate_dataset.py` | Script that created the dataset |
| `data.py` | Cleaning (imputing missing clicks/impressions), KPIs (ROI, ROAS, CPA, CPL, CTR), conversion index and budget plan |
| `helpers.py` | Chart wrapper and colours |
| `shell.py` | Sidebar, filters and report-level filter callbacks |
| `pages/` | Overview, Campaign ROI, Channel effectiveness, High leads low conversion, Timing & products, Budget planner, Dataset, Data & assumptions |
| `report/build_report.py` | Builds the PDF report (run from the repo root) |

Assumptions: ROI = (Revenue − Spend) ÷ Spend × 100; revenue is as attributed in the data; offline events have no clicks or impressions; missing digital clicks/impressions are filled from the format's median CTR.
