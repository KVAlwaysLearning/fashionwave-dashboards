import dash
from dash import html, callback, Output, dash_table
import pandas as pd
import plotly.express as px
from Boxify.shell import FILTERS
from Boxify.data import MODEL, COEFS
from Boxify.helpers import bx, data, rate_by, RISK_COLORS, PLAN_COLORS, ORDER
from common.ui import chart, page_header, insight, empty_figure, kpi, inr, TABLE_CELL, TABLE_HEADER, TABLE_HOVER, style

dash.register_page(__name__, path="/boxify/churn-prediction", name="Churn prediction", order=4, icon="⚑")

layout = html.Div([
    page_header("Churn prediction", "A logistic-regression model that flags subscribers likely to cancel within their first 6 months."),
    html.Div(id="bx-pred-body"),
])

NICE = {"EngagementScore": "Engagement score (+1 std)", "Age": "Age (+1 std)"}


def nice(f):
    if f in NICE:
        return NICE[f]
    k, _, v = f.partition("_")
    return f"{ {'Location': 'Location', 'PaymentMode': 'Payment', 'Gender': 'Gender', 'SubscriptionType': 'Plan'}.get(k, k)}: {v}"


@callback(Output("bx-pred-body", "children"), *FILTERS)
def update(start, end, subs, locs, xf):
    base, d, D = data(start, end, subs, locs, xf)
    if d.empty or not MODEL:
        return chart(empty_figure("No model results: run Boxify/model/train_model.py"), "full")
    m = MODEL
    act = d[d.Status == "Active"]
    hi = act[act.RiskBand == "High risk"]
    cards = html.Div(className="kpi-row", children=[
        kpi("Model quality (AUC)", f"{m['auc']:.2f}", "0.5 = guess, 1.0 = perfect", "good"),
        kpi("Accuracy", f"{100*m['accuracy']:.0f}%", f"precision {100*m['precision']:.0f}% · recall {100*m['recall']:.0f}%"),
        kpi("Top 10% riskiest", f"{100*m['top10_churn_rate']:.0f}%", f"actually churned (average {100*m['base_rate']:.0f}%)", "good"),
        kpi("High-risk active subscribers", f"{len(hi):,}", f"{inr(hi['MonthlyValue'].sum())} monthly revenue at risk", "bad"),
    ])
    co = COEFS[~COEFS.Feature.str.startswith("SubscriptionType")].copy()
    co["Driver"] = co.Feature.map(nice)
    co = co.reindex(co.Coefficient.abs().sort_values(ascending=False).index).head(12).sort_values("OddsRatio")
    co["Effect"] = co["OddsRatio"].map(lambda v: "Raises churn risk" if v > 1 else "Lowers churn risk")
    f1 = px.bar(co, x="OddsRatio", y="Driver", orientation="h", color="Effect", text_auto=".2f",
                color_discrete_map={"Raises churn risk": "#FF4F6D", "Lowers churn risk": "#39FF14"},
                title="What drives churn risk (odds ratio; 1 = no effect)")
    f1.add_vline(x=1, line_dash="dot", line_color="#7FA889"); f1.update_xaxes(title=None); f1.update_yaxes(title=None)
    rb = D("RiskBand")
    rb = rb[rb.Status == "Active"].groupby(["RiskBand", "SubscriptionType"]).size().reset_index(name="Subscribers")
    rb["RiskBand"] = pd.Categorical(rb["RiskBand"], ORDER["RiskBand"], ordered=True)
    rb = rb.sort_values("RiskBand"); rb["RiskBand"] = rb["RiskBand"].astype(str)
    f2 = px.bar(rb, x="RiskBand", y="Subscribers", color="SubscriptionType", custom_data=["SubscriptionType"],
                color_discrete_map=PLAN_COLORS, text_auto=",", title="Active subscribers by predicted risk")
    f2.update_yaxes(title=None); f2.update_xaxes(title=None)
    hr = D("RiskBand").copy()
    hr["Predicted"] = pd.cut(hr["RiskScore"], [-0.01, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1.0],
                             labels=["0–10%", "10–20%", "20–30%", "30–40%", "40–50%", "50–60%", "60–70%", "70–80%", "80–90%", "90–100%"])
    known = hr[hr.JoinDate <= pd.Timestamp("2026-05-31")]
    cal = known.groupby("Predicted", observed=True).EarlyChurn.mean().reset_index()
    cal["Actual early churn %"] = 100 * cal["EarlyChurn"]; cal["Predicted"] = cal["Predicted"].astype(str)
    f3 = px.bar(cal, x="Predicted", y="Actual early churn %", text_auto=".0f",
                title="Check: actual early churn by predicted risk")
    f3.update_traces(marker_color="#00FFA3"); f3.update_yaxes(title=None, ticksuffix="%"); f3.update_xaxes(title="Predicted risk")
    top = act.sort_values("RiskScore", ascending=False).head(12)[
        ["CustomerID", "SubscriptionType", "Location", "AgeGroup", "EngagementScore", "TenureMonths", "RiskScore"]].copy()
    top["RiskScore"] = top["RiskScore"].map(lambda v: f"{100*v:.0f}%")
    top.columns = ["Customer", "Plan", "Location", "Age", "Engagement", "Months", "Risk"]
    table = html.Div(className="card half", children=[
        html.H3("Highest-risk active subscribers: contact first"),
        dash_table.DataTable(top.to_dict("records"), [{"name": c, "id": c} for c in top.columns],
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
    ])
    r = m["rule"]
    rule_card = html.Div(className="card half", children=[
        html.H3("A simple rule the team can use today"),
        html.P([html.B(r["text"]), f" covers {100*r['share']:.0f}% of subscribers, and {100*r['early_churn_rate']:.0f}% of them "
                f"cancelled within 6 months (vs {100*r['others_rate']:.0f}% of everyone else)."], className="muted",
               style={"fontSize": "14px", "color": "#D8FFE0"}),
        html.H3("About the model"),
        html.Ul([
            html.Li(f"Logistic regression trained on {m['train_rows']:,} subscribers who joined 6+ months ago; tested on {m['test_rows']:,}."),
            html.Li("Inputs: plan, location, gender, payment mode, age and engagement score."),
            html.Li("Annual subscribers can't cancel before month 12 (churn happens at cycle end), so plan is left off the driver chart."),
            html.Li("Risk bands: High ≥ 60%, Medium 35–60%, Low < 35%. Trained offline; scores are stored with the data."),
        ]),
    ])
    return [
        cards,
        insight("Low engagement is the biggest driver of churn, followed by paying with 'Other' or PayPal and living in Jaipur, "
                "Indore or Lucknow. The model's riskiest 10% of subscribers really do churn far more often, so it can be used "
                "to target retention offers."),
        html.Div(className="grid", children=[
            chart(style(f1, 400), "half"),
            bx(f2, "RiskBand:x|SubscriptionType:c0", "bx-pred-band", xf, height=400),
            chart(style(f3, legend=False), "half"),
            rule_card, table,
        ]),
    ]
