# Case Studies

Business and data analytics case studies: exploratory analysis, insights, recommendations, reports and interactive dashboards.

**Live site:** https://case-studies.onrender.com

| Case study | Question | Dashboards | Report |
|---|---|---|---|
| [FashionWave](FashionWave/) | What drives sales, profit and weekend performance at a 50-store fashion retailer? | [/fashionwave](https://case-studies.onrender.com/fashionwave) | [PDF](FashionWave/report/FashionWave_Sales_Analysis_Report.pdf) |
| [Boxify](Boxify/) | Why do subscription-box customers cancel, and who will cancel next? | [/boxify](https://case-studies.onrender.com/boxify) | [PDF](Boxify/report/Boxify_Churn_Analysis_Report.pdf) |
| [TastyBites](TastyBites/) | Which products make money, how do discounts hurt margins, and which prices can rise? | [/tastybites](https://case-studies.onrender.com/tastybites) | [PDF](TastyBites/report/TastyBites_Pricing_Profitability_Report.pdf) |
| [GlowUp](GlowUp/) | Which marketing campaigns pay back, and where should the budget go? | [/glowup](https://case-studies.onrender.com/glowup) | [PDF](GlowUp/report/GlowUp_Marketing_ROI_Report.pdf) |
| [ToyJoy](ToyJoy/) | Which toys are overstocked or out of stock, and how should we stock for each season? | [/toyjoy](https://case-studies.onrender.com/toyjoy) | [PDF](ToyJoy/report/ToyJoy_Seasonal_Inventory_Report.pdf) |

## How the site works
- **Landing page** (`/`): one card per case study with headline KPIs and links to its dashboards, report and code.
- **Top navigation** on every page switches between Home and the case studies.
- **Left sidebar** lists the dashboards and filters for the current case study.
- **Report-level filtering:** clicking any bar, point, slice or bubble filters every page of that case study. Filters are kept separately for each case study, and **Reset all** clears them.

## Repository structure
```
app.py            hub app: top navigation, landing page routing, sidebars (run by gunicorn)
registry.py       list of case studies shown on the landing page and in the navigation
pages/home.py     landing page
common/ui.py      shared theme, KPI cards, charts and cross-filter helpers
assets/           neon theme (style.css), animated background (background.js), downloadable reports
FashionWave/      data, pages, sidebar/filters (shell.py), report
Boxify/           data, pages, sidebar/filters (shell.py), churn model, report
TastyBites/       data, pages, sidebar/filters (shell.py), pricing helpers, report
GlowUp/           data, pages, sidebar/filters (shell.py), budget planner, report
ToyJoy/           data, pages, sidebar/filters (shell.py), forecast, reorder simulation, report
requirements.txt  packages for the web app
render.yaml       Render settings
```

## Run locally
```
pip install -r requirements.txt
python app.py          # http://127.0.0.1:8050
```

## Deploy on Render
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn app:server --bind 0.0.0.0:$PORT --workers 1 --timeout 120`
- Root directory: *(empty, the repository root)* · Environment variable `PYTHON_VERSION` = `3.12.8`

## Add a new case study
1. Create a folder (e.g. `NewStudy/`) with `__init__.py`, `data.py`, `shell.py` (sidebar, filter store and callbacks; give every component id a unique prefix) and `pages/` (each page calls `dash.register_page(__name__, path="/newstudy/...")`).
2. Import its pages and shell in `app.py`, add its sidebar and filter bar to the layout, and add its keys to the show/hide script.
3. Add an entry to `registry.py` and a `headline()` branch in `pages/home.py`.
