# FashionWave Sales Dashboards

Multi-page dashboard web app for the FashionWave retail case study (Plotly Dash, deployed on Render).
Neon green-on-black theme with glow and hover effects and an animated particle background (`assets/background.js`).

## Dashboards (left sidebar)
| Page | Answers |
|---|---|
| Overview | Total sales, profit, margin, AOV, units, weekly sales per store, weekend ÷ weekday ratio |
| Categories & products | Revenue, profit, margin and units by category; lowest-margin products |
| Weekend vs weekday | Why weekend sales are flat: daily sales, discounts, margin and customer mix |
| Discount impact | Margin and volume by discount level; policy breaches above 30% |
| Store performance | Underperforming stores and why (footfall, discount, margin, cash share) |
| Customer segments | New vs returning customers and four behaviour-based segments |
| Dataset | Browse, sort and download the cleaned data (respects filters); data dictionary |
| Data & assumptions | Cleaning steps, definitions and assumptions |

Filters for date range, store and category apply to every page.

### Report-level cross-filtering
- Click any bar, line point, pie slice or bubble to filter **every visual on every page** (like Power BI).
- The clicked chart keeps its other values but fades them; months clicked on a line chart are shaded.
- Click the same element again to remove it, or click a chip in the "Active filters" bar.
- Stacked bars filter on both dimensions (e.g. Weekday + New customer).
- **Reset all** (top bar or sidebar) clears chart selections and sidebar filters.
- Selections are kept while you move between pages (browser session).

## Project structure
```
app.py            app shell: sidebar, filters, page container
data.py           loads and cleans the CSV, KPI formulas, filter helper
components.py     KPI cards, chart styling, number formats
pages/            one file per dashboard
assets/style.css  neon theme and hover effects
assets/background.js  animated particle background
data/fashionwave_sales.csv
requirements.txt  Python packages
render.yaml       Render settings
```

## Run locally
```
pip install -r requirements.txt
python app.py        # open http://127.0.0.1:8050
```

## Deploy on Render
1. Push this folder to a GitHub repository.
2. On render.com: **New → Web Service** and connect the repository.
3. Settings:
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn app:server --workers 1 --timeout 120`
   - Instance type: Free
4. Click **Create Web Service**. Render redeploys automatically on every push.

## Add a new dashboard
Create `pages/my_page.py` with:
```python
import dash
from dash import html, callback, Input, Output
from data import filtered, apply_xf
from components import xchart
dash.register_page(__name__, path="/my-page", name="My page", order=8, icon="★")
layout = html.Div([html.Div(id="my-body")])

@callback(Output("my-body", "children"),
          Input("f-dates", "start_date"), Input("f-dates", "end_date"),
          Input("f-stores", "value"), Input("f-cats", "value"), Input("xf", "data"))
def update(start, end, stores, cats, xf):
    base = filtered(start, end, stores, cats)
    d = apply_xf(base, xf)                       # fully filtered data (KPIs)
    fig = ...                                    # build from apply_xf(base, xf, exclude=("Category",))
    return xchart(fig, "Category:x", "my-chart", xf)   # clicks on x become a Category filter
```
Spec format: `Dimension:source`, where source is `x`, `y`, `label` (pie) or `c0` (first `custom_data` column).
Dimensions: Month, Category, StoreID, DayType, DayName, DiscountBand, CustomerType, PaymentMode, ProductID, Segment.
```
```
It appears in the sidebar automatically. Use `order` to set its position.
