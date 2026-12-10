import dash
from dash import html
from Boxify.data import QUALITY
from common.ui import kpi, page_header

dash.register_page(__name__, path="/boxify/data-quality", name="Data & assumptions", order=7, icon="ⓘ")
q = QUALITY
layout = html.Div([
    page_header("Data quality and assumptions", "How the raw subscriber data was cleaned and which assumptions the analysis uses."),
    html.Div(className="kpi-row", children=[
        kpi("Raw rows", f"{q['raw_rows']:,}"), kpi("Duplicate IDs", f"{q['duplicates']:,}"),
        kpi("Blank age", f"{q['missing_age']:,}", "age group 'Unknown'"),
        kpi("Blank location", f"{q['missing_location']:,}", "labelled 'Unknown'"),
        kpi("Rows analysed", f"{q['clean_rows']:,}"),
    ]),
    html.Div(className="card full", children=[
        html.H3("Definitions and assumptions"),
        html.Ul([
            html.Li("Period: subscribers who joined between 1 Dec 2023 and 30 Nov 2026 (3 years). Synthetic dataset built for this case study."),
            html.Li("Churned = has a cancel date. Active = no cancel date as of 30 Nov 2026."),
            html.Li("Subscriptions renew monthly; churn can only happen at the end of a cycle (1, 3 or 12 months)."),
            html.Li("Monthly churn rate = cancellations in the month ÷ subscribers active at the start of the month."),
            html.Li("Customer lifetime value (CLV) = TotalSpent. Subscription duration = months from join to cancel (or 30 Nov 2026)."),
            html.Li("Engagement rate uses the EngagementScore (0–100); 'engaged' means a score above 60."),
            html.Li("Revenue lost = monthly value (₹999 Monthly, ₹899 Quarterly, ₹799 Annual per box) of customers who cancelled in the last 12 months × 12."),
            html.Li("Churn model: logistic regression predicting cancellation within 6 months, trained on customers who joined 6+ months ago."),
            html.Li("No external customer behaviour data is used."),
        ]),
    ]),
])
