import dash
from dash import html
from ToyJoy.data import QUALITY, CAPACITY, LEAD_WEEKS
from common.ui import kpi, page_header

dash.register_page(__name__, path="/toyjoy/data-quality", name="Data & assumptions", order=8, icon="ⓘ")
q = QUALITY
layout = html.Div([
    page_header("Data quality and assumptions", "How the raw inventory data was cleaned and which assumptions the analysis uses."),
    html.Div(className="kpi-row", children=[
        kpi("Raw rows", f"{q['raw_rows']:,}"), kpi("Duplicates removed", f"{q['duplicates']:,}", "", "bad"),
        kpi("Blank stock counts", f"{q['missing_stock']:,}", "interpolated", "bad"),
        kpi("Inconsistent categories", f"{q['bad_category']:,}", "standardised", "bad"),
        kpi("Rows analysed", f"{q['clean_rows']:,}"),
    ]),
    html.Div(className="card full", children=[
        html.H3("Cleaning steps"),
        html.Ul([
            html.Li(f"{q['duplicates']} exact duplicate rows removed."),
            html.Li(["Category labels standardised to Action Figures, Puzzles, Dolls and Board Games. Variants found: ",
                     ", ".join(f'"{v}"' for v in q["bad_category_labels"]), "."]),
            html.Li("Blank stock counts filled by linear interpolation between the same product and store's previous and next weeks "
                    "(stock moves smoothly week to week); flagged as imputed."),
            html.Li("The brief lists ProductID twice; the data has one ProductID column."),
        ]),
        html.H3("Definitions and assumptions"),
        html.Ul([
            html.Li("Period: weeks ending 3 Dec 2023 – 29 Nov 2026 (3 years, 157 weeks). Synthetic dataset built for this case study. Amounts in ₹."),
            html.Li("Years run Dec–Nov so each includes one Diwali and one Christmas. Seasons follow the Indian calendar: Diwali (3 weeks before to "
                    "1 week after), Christmas & New Year (15 Dec – 7 Jan), Children's Day (week of 14 Nov), Summer Holidays (mid-Apr – early Jun), "
                    "Back to School (mid-Jun – early Jul)."),
            html.Li("Stockout = a product-store week that ended with zero stock. Lost sales = usual in-stock sales for that product, store, season and "
                    "year minus actual sales. Demand = sales + lost sales."),
            html.Li("Excess inventory = stock above 1.25 × the next 13 weeks of demand (actual demand for Jan 2026; forecast for Nov 2026)."),
            html.Li("Holding cost = 25% of inventory value per year."),
            html.Li(f"Supplier lead time: {LEAD_WEEKS} weeks, stock reviewed weekly."),
            html.Li("Warehouse capacity (units): " + ", ".join(f"{k} {v:,}" for k, v in CAPACITY.items()) + "."),
            html.Li("No external data is used. Prices rise about 4% each April."),
        ]),
    ]),
])
