import dash
from dash import html, dcc
from registry import CASE_STUDIES, GITHUB
from common.ui import inr

dash.register_page(__name__, path="/", name="Home", order=0, title="Case Studies · Business & Data Analytics")


def headline(key):
    if key == "fashionwave":
        from FashionWave.data import DF, kpis
        k = kpis(DF)
        return [("Sales", inr(k["revenue"])), ("Profit margin", f"{k['margin']:.1f}%"),
                ("Weekend ÷ weekday", f"{k['wk_ratio']:.2f}×")]
    if key == "boxify":
        from Boxify.data import DF, kpis
        k = kpis(DF)
        return [("Subscribers", f"{k['customers']:,}"), ("Monthly churn", f"{k['monthly_churn_12m']:.1f}%"),
                ("Lost to churn / yr", inr(k["lost_arr_12m"]))]
    if key == "tastybites":
        from TastyBites.data import DF, kpis
        k = kpis(DF)
        return [("Revenue", inr(k["revenue"])), ("Profit margin", f"{k['margin']:.1f}%"),
                ("Lost to discounts", inr(k["discount_given"]))]
    if key == "glowup":
        from GlowUp.data import DF, kpis
        k = kpis(DF)
        return [("Campaign spend", inr(k["spend"])), ("Overall ROI", f"{k['roi']:.0f}%"),
                ("Cost per customer", inr(k["cpa"]))]
    if key == "toyjoy":
        from ToyJoy.data import DF, kpis, POST
        k = kpis(DF)
        return [("Inventory turnover", f"{k['turnover']:.1f}× / yr"), ("Post-holiday excess", inr(POST["Excess value"].sum())),
                ("Lost sales (est.)", inr(k["lost_revenue"]))]
    return []


def card(cs):
    return html.Div(className="cs-card", children=[
        html.Div(className="cs-top", children=[html.Div(cs["code"], className="brand-logo"),
                                               html.Div([html.Div(cs["name"], className="cs-name"),
                                                         html.Div(cs["tag"], className="cs-tag")])]),
        html.H3(cs["title"], className="cs-title"),
        html.P(cs["summary"], className="cs-summary"),
        html.Div(className="cs-kpis", children=[
            html.Div([html.Div(v, className="cs-kv"), html.Div(l, className="cs-kl")]) for l, v in headline(cs["key"])]),
        html.Div(className="cs-actions", children=[
            dcc.Link("Open dashboards →", href=cs["prefix"], className="neon-btn solid"),
            html.A("Report (PDF)", href=cs["report"], target="_blank", className="neon-btn"),
            html.A("Code", href=cs["repo"], target="_blank", className="neon-btn ghost"),
        ]),
    ])


layout = html.Div(className="home", children=[
    html.Div(className="hero", children=[
        html.Div("Business & data analytics", className="hero-kicker"),
        html.H1("Case Studies"),
        html.P("Interactive dashboards, analysis and recommendations for real-world business problems. "
               "Pick a case study to explore its dashboards; every chart is clickable and filters the whole report."),
    ]),
    html.Div(className="cs-grid", children=[card(cs) for cs in CASE_STUDIES]),
    html.Div(className="home-foot", children=[
        "Built with Python, pandas and Plotly Dash · ",
        html.A("Source code on GitHub", href=GITHUB, target="_blank"),
    ]),
])
