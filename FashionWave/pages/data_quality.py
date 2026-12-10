import dash
from dash import html
from FashionWave.data import QUALITY, POLICY_MAX_DISCOUNT, MIN_DATE, MAX_DATE
from FashionWave.components import kpi, page_header

dash.register_page(__name__, path="/fashionwave/data-quality", name="Data & assumptions", order=7, icon="ⓘ")

q = QUALITY
layout = html.Div([
    page_header("Data quality and assumptions", "How the raw data was cleaned before analysis."),
    html.Div(className="kpi-row", children=[
        kpi("Raw rows", f"{q['raw_rows']:,}"),
        kpi("Duplicates removed", f"{q['duplicates']:,}"),
        kpi("Blank discount", f"{q['missing_discount']:,}", "treated as 0%"),
        kpi("Blank customer type", f"{q['missing_customer']:,}", "labelled 'Unknown'"),
        kpi(f"Discounts above {POLICY_MAX_DISCOUNT}%", f"{q['policy_breaches']:,}", "flagged as policy breach", "bad"),
        kpi("Rows analysed", f"{q['clean_rows']:,}"),
    ]),
    html.Div(className="card full", children=[
        html.H3("Definitions and assumptions"),
        html.Ul([
            html.Li(f"Period: {MIN_DATE:%d %b %Y} to {MAX_DATE:%d %b %Y} (2 years). Synthetic dataset built for this case study."),
            html.Li("Revenue = Quantity × UnitPrice × (1 − Discount ÷ 100). Cost = Quantity × CostPerUnit. Profit = Revenue − Cost."),
            html.Li("Profit margin = Profit ÷ Revenue. Average order value = Revenue ÷ number of unique invoices."),
            html.Li("Weekend = Saturday and Sunday. Weekend vs weekday ratio compares average sales per calendar day."),
            html.Li("Discount impact = margin on full-price sales minus margin on discounted sales."),
            html.Li(f"Discounts above {POLICY_MAX_DISCOUNT}% are kept in the analysis but flagged, because policy limits discounts to {POLICY_MAX_DISCOUNT}%."),
            html.Li("Festive periods (Diwali, Christmas/New Year, end-of-season sales, Holi, Eid) are expected to lift sales."),
            html.Li("No external data is used."),
        ]),
    ]),
])
