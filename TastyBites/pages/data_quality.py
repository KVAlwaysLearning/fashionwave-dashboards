import dash
from dash import html
from TastyBites.data import QUALITY
from common.ui import kpi, page_header

dash.register_page(__name__, path="/tastybites/data-quality", name="Data & assumptions", order=7, icon="ⓘ")
q = QUALITY
layout = html.Div([
    page_header("Data quality and assumptions", "How the raw order data was cleaned and which assumptions the analysis uses."),
    html.Div(className="kpi-row", children=[
        kpi("Raw rows", f"{q['raw_rows']:,}"), kpi("Duplicates", f"{q['duplicates']:,}"),
        kpi("Blank discount", f"{q['missing_discount']:,}", "treated as 0%"),
        kpi("Inconsistent categories", f"{q['bad_category']:,}", "standardised", "bad"),
        kpi("Discounts above 25%", f"{q['policy_breaches']:,}", "flagged as breach", "bad"),
        kpi("Rows analysed", f"{q['clean_rows']:,}"),
    ]),
    html.Div(className="card full", children=[
        html.H3("Cleaning steps"),
        html.Ul([
            html.Li(["Category labels standardised to Beverages, Snacks and Meals. Variants found: ",
                     ", ".join(f'"{v}"' for v in q["bad_category_labels"]), "."]),
            html.Li("Blank discounts treated as 0% (no discount recorded)."),
            html.Li("Discounts above the 25% policy limit kept in the analysis but flagged as breaches."),
        ]),
        html.H3("Definitions and assumptions"),
        html.Ul([
            html.Li("Period: 1 Dec 2024 – 30 Nov 2026 (2 years). Synthetic dataset built for this case study."),
            html.Li("Revenue = Quantity × UnitPrice × (1 − Discount ÷ 100). Profit = Revenue − Quantity × CostPerUnit. Delivery costs are not included."),
            html.Li("Discount impact = gross sales − net revenue = profit lost to discounts (cost doesn't change with discount)."),
            html.Li("Product groups: Stars (units above median, margin above overall), Volume traps (high units, low margin), Hidden gems (low units, high margin), Underperformers (low, low)."),
            html.Li("Price sensitivity: products repriced in Dec 2025 are judged on volume vs the trend of unchanged products; others on how much more they sell at 15%+ discount."),
            html.Li("Customers are sensitive to price changes above 10%, so suggested rises stay at or below 10%."),
            html.Li("No external data is used."),
        ]),
    ]),
])
