import dash
from dash import html, callback, Output
import plotly.express as px
from Boxify.shell import FILTERS
from Boxify.data import kpis, monthly_churn
from Boxify.helpers import bx, data, rate_by, STATUS_COLORS, PLAN_COLORS
from common.ui import kpi, chart, inr, page_header, insight, empty_figure

dash.register_page(__name__, path="/boxify", name="Overview", order=0, icon="◎")

layout = html.Div([
    page_header("Churn overview", "How many subscribers Boxify keeps, how many it loses each month, and what churn costs."),
    html.Div(id="bx-ov-body"),
])


@callback(Output("bx-ov-body", "children"), *FILTERS)
def update(start, end, subs, locs, xf):
    base, d, D = data(start, end, subs, locs, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    k = kpis(d)
    up = k["monthly_churn_12m"] - k["monthly_churn_prev"]
    cards = html.Div(className="kpi-row", children=[
        kpi("Subscribers", f"{k['customers']:,}", f"{k['active']:,} active · {k['churned']:,} churned"),
        kpi("Monthly churn rate", f"{k['monthly_churn_12m']:.1f}%", f"last 12 months ({up:+.1f} pts vs year before)",
            "bad" if up > 0 else "good"),
        kpi("Churned within 6 months", f"{k['early_share']:.0f}%", "of all cancellations", "bad"),
        kpi("Avg lifetime value", inr(k["clv_all"]), f"churned {inr(k['clv_churned'])} · active {inr(k['clv_active'])}"),
        kpi("Avg subscription", f"{k['duration']:.1f} mo", f"churned stay {k['duration_churned']:.1f} mo"),
        kpi("Revenue lost to churn", inr(k["lost_arr_12m"]), "annualised, cancellations in last 12 months", "bad"),
    ])
    mc = monthly_churn(D("CancelMonth"))
    f1 = px.line(mc, x="Month", y="ChurnRate", markers=True, title="Monthly churn rate (cancellations ÷ active at month start)")
    f1.update_yaxes(title=None, ticksuffix="%"); f1.update_xaxes(title=None)
    f1.add_vrect(x0="2025-11-15", x1="2026-11-30", fillcolor="#FF4F6D", opacity=0.06, line_width=0, layer="below",
                 annotation_text="last 12 months", annotation_position="top left", annotation_font_color="#FF8296")
    mj = monthly_churn(D("JoinMonth"))
    f2 = px.bar(mj, x="Month", y="NewSubscribers", title="New subscribers per month")
    f2.update_traces(marker_color="#00FFA3"); f2.update_yaxes(title=None); f2.update_xaxes(title=None)
    st = D("Status").groupby("Status").size().reset_index(name="Customers")
    f3 = px.pie(st, names="Status", values="Customers", hole=0.55, color="Status", color_discrete_map=STATUS_COLORS,
                title="Active vs churned subscribers")
    pl = rate_by(D("SubscriptionType"), "SubscriptionType")
    f4 = px.bar(pl, x="SubscriptionType", y="Churn rate %", color="SubscriptionType", color_discrete_map=PLAN_COLORS,
                text_auto=".1f", title="Churn rate by subscription plan")
    f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    return [
        cards,
        insight(f"Monthly churn has risen to {k['monthly_churn_12m']:.1f}% over the last 12 months, up {up:.1f} points on the "
                f"year before, and {k['early_share']:.0f}% of cancellations happen within the first 6 months. "
                "Churn is mostly an early-life problem."),
        html.Div(className="grid", children=[
            bx(f1, "CancelMonth:x", "bx-ov-trend", xf, "full", 340, legend=False),
            bx(f2, "JoinMonth:x", "bx-ov-joins", xf, legend=False),
            bx(f3, "Status:label", "bx-ov-status", xf),
            bx(f4, "SubscriptionType:x", "bx-ov-plan", xf, legend=False),
            html.Div(className="card half", children=[
                html.H3("How the KPIs are defined"),
                html.Ul([
                    html.Li("Monthly churn rate = cancellations in a month ÷ subscribers active at the start of that month."),
                    html.Li("Lifetime value (CLV) = total amount a customer has paid (TotalSpent)."),
                    html.Li("Subscription duration = months from join date to cancel date (or to 30 Nov 2026 if active)."),
                    html.Li("Revenue lost = monthly value of customers who cancelled in the last 12 months × 12."),
                ]),
            ]),
        ]),
    ]
