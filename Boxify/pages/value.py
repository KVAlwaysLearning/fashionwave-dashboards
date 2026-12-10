import dash
from dash import html, callback, Output
import numpy as np
import pandas as pd
import plotly.express as px
from Boxify.shell import FILTERS
from Boxify.data import kpis, CYCLE_MONTHS
from Boxify.helpers import bx, data, rate_by, STATUS_COLORS, PLAN_COLORS, ORDER
from common.ui import chart, page_header, insight, empty_figure, kpi, inr

dash.register_page(__name__, path="/boxify/lifetime-value", name="Lifetime value & revenue", order=3, icon="₹")

layout = html.Div([
    page_header("Lifetime value and revenue lost", "What churned and active customers are worth, how long they stay and what churn costs."),
    html.Div(id="bx-val-body"),
])


def retention_curve(d):
    rows = []
    for plan, g in d.groupby("SubscriptionType"):
        for m in range(0, 25):
            eligible = g[g["JoinDate"] <= pd.Timestamp("2026-11-30") - pd.DateOffset(months=m)]
            if len(eligible) < 30:
                continue
            stayed = ((~eligible["Churned"]) | (eligible["TenureMonths"] > m - 0.05)).mean()
            rows.append({"SubscriptionType": plan, "Months": m, "Still subscribed %": 100 * stayed})
    return pd.DataFrame(rows)


@callback(Output("bx-val-body", "children"), *FILTERS)
def update(start, end, subs, locs, xf):
    base, d, D = data(start, end, subs, locs, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    k = kpis(d)
    cards = html.Div(className="kpi-row", children=[
        kpi("Avg CLV: churned", inr(k["clv_churned"]), f"stayed {k['duration_churned']:.1f} months on average", "bad"),
        kpi("Avg CLV: active", inr(k["clv_active"]), "paid so far, still subscribed", "good"),
        kpi("Monthly revenue lost", inr(k["lost_mrr_12m"]), "recurring revenue of last 12 months' cancellations", "bad"),
        kpi("Annualised revenue lost", inr(k["lost_arr_12m"]), "monthly revenue lost × 12", "bad"),
        kpi("Early-churn shortfall", inr(k["early_shortfall"]), "revenue missed by leaving before month 6", "bad"),
        kpi("Active monthly revenue", inr(k["mrr_active"]), "from current subscribers"),
    ])
    s = D("Status").groupby("Status").agg(CLV=("TotalSpent", "mean"), Tenure=("TenureMonths", "mean")).reset_index()
    f1 = px.bar(s, x="Status", y="CLV", color="Status", color_discrete_map=STATUS_COLORS, text_auto=".4s",
                title="Average lifetime value: churned vs active")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    ps = D("SubscriptionType", "Status").groupby(["SubscriptionType", "Status"]).TotalSpent.mean().reset_index()
    ps["SubscriptionType"] = pd.Categorical(ps["SubscriptionType"], ORDER["SubscriptionType"], ordered=True)
    ps = ps.sort_values("SubscriptionType"); ps["SubscriptionType"] = ps["SubscriptionType"].astype(str)
    f2 = px.bar(ps, x="SubscriptionType", y="TotalSpent", color="Status", barmode="group", custom_data=["Status"],
                color_discrete_map=STATUS_COLORS, text_auto=".3s", title="Average lifetime value by plan and status")
    f2.update_yaxes(title=None, tickprefix="₹"); f2.update_xaxes(title=None)
    tb = D("TenureBand").groupby(["TenureBand", "Status"]).size().reset_index(name="Subscribers")
    tb["TenureBand"] = pd.Categorical(tb["TenureBand"], ORDER["TenureBand"], ordered=True)
    tb = tb.sort_values("TenureBand"); tb["TenureBand"] = tb["TenureBand"].astype(str)
    f3 = px.bar(tb, x="TenureBand", y="Subscribers", color="Status", barmode="stack", custom_data=["Status"],
                color_discrete_map=STATUS_COLORS, title="How long subscribers stay (subscription duration)")
    f3.update_yaxes(title=None); f3.update_xaxes(title=None)
    rc = retention_curve(D("SubscriptionType", "TenureBand", "Status"))
    f4 = px.line(rc, x="Months", y="Still subscribed %", color="SubscriptionType", custom_data=["SubscriptionType"],
                 color_discrete_map=PLAN_COLORS, title="Retention curve: % still subscribed after N months")
    f4.update_yaxes(title=None, ticksuffix="%", range=[0, 101]); f4.update_xaxes(title="Months since joining", dtick=3)
    f4.add_vline(x=6, line_dash="dot", line_color="#FF4F6D")
    return [
        cards,
        insight(f"A churned subscriber is worth {inr(k['clv_churned'])} on average, against {inr(k['clv_active'])} for an "
                f"active one. Cancellations in the last 12 months removed {inr(k['lost_mrr_12m'])} of monthly recurring "
                f"revenue, about {inr(k['lost_arr_12m'])} a year. Monthly-plan retention drops fastest in the first 6 months."),
        html.Div(className="grid", children=[
            bx(f1, "Status:x", "bx-val-clv", xf, legend=False),
            bx(f2, "SubscriptionType:x|Status:c0", "bx-val-plan", xf),
            bx(f3, "TenureBand:x|Status:c0", "bx-val-tenure", xf),
            bx(f4, "SubscriptionType:c0", "bx-val-curve", xf),
        ]),
    ]
