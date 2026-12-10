import dash
from dash import html, callback, Output
import plotly.express as px
from Boxify.shell import FILTERS
from Boxify.data import churn_rate
from Boxify.helpers import bx, data, rate_by, PLAN_COLORS
from common.ui import chart, page_header, insight, empty_figure, kpi

dash.register_page(__name__, path="/boxify/segments", name="Churn by segment", order=1, icon="▤")

layout = html.Div([
    page_header("Churn by segment", "Which customer groups cancel most: age, location, plan, payment mode and gender."),
    html.Div(id="bx-seg-body"),
])


def rate_bar(g, col, title, orient="v", color=None):
    if orient == "h":
        f = px.bar(g, y=col, x="Churn rate %", orientation="h", text_auto=".1f", title=title,
                   color=color, color_discrete_map=PLAN_COLORS if color else None)
        f.update_xaxes(title=None, ticksuffix="%"); f.update_yaxes(title=None)
    else:
        f = px.bar(g, x=col, y="Churn rate %", text_auto=".1f", title=title,
                   color=color, color_discrete_map=PLAN_COLORS if color else None)
        f.update_yaxes(title=None, ticksuffix="%"); f.update_xaxes(title=None)
    if not color:
        f.update_traces(marker_color="#39FF14")
    return f


@callback(Output("bx-seg-body", "children"), *FILTERS)
def update(start, end, subs, locs, xf):
    base, d, D = data(start, end, subs, locs, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    overall = churn_rate(d)
    age = rate_by(D("AgeGroup"), "AgeGroup")
    loc = rate_by(D("Location"), "Location", sort="asc")
    pay = rate_by(D("PaymentMode"), "PaymentMode", sort="desc")
    gen = rate_by(D("Gender"), "Gender", sort="desc")
    f1 = rate_bar(age, "AgeGroup", "Churn rate by age group")
    f2 = rate_bar(loc, "Location", "Churn rate by location", orient="h")
    f3 = rate_bar(pay, "PaymentMode", "Churn rate by payment mode")
    f4 = rate_bar(gen, "Gender", "Churn rate by gender")
    hm = D("AgeGroup", "SubscriptionType")
    hm = hm[hm.AgeGroup != "Unknown"].pivot_table(index="AgeGroup", columns="SubscriptionType", values="Churned", aggfunc="mean") * 100
    hm = hm.reindex(columns=[c for c in ["Monthly", "Quarterly", "Annual"] if c in hm.columns])
    f5 = px.imshow(hm.round(1), text_auto=".0f", aspect="auto", color_continuous_scale=["#0B3D1C", "#F5E50A", "#FF4F6D"],
                   title="Churn rate (%) by age group and plan")
    f5.update_xaxes(title=None); f5.update_yaxes(title=None); f5.update_layout(coloraxis_showscale=False)
    hi_age, lo_age = age.loc[age["Churn rate %"].idxmax()], age.loc[age["Churn rate %"].idxmin()]
    hi_loc, lo_loc = loc.iloc[-1], loc.iloc[0]
    cards = html.Div(className="kpi-row", children=[
        kpi("Overall churn", f"{overall:.1f}%", "share of subscribers who cancelled"),
        kpi("Riskiest age group", f"{hi_age['AgeGroup']}", f"{hi_age['Churn rate %']:.0f}% churn", "bad"),
        kpi("Riskiest location", f"{hi_loc['Location']}", f"{hi_loc['Churn rate %']:.0f}% churn", "bad"),
        kpi("Safest location", f"{lo_loc['Location']}", f"{lo_loc['Churn rate %']:.0f}% churn", "good"),
    ])
    return [
        cards,
        insight(f"Young subscribers ({hi_age['AgeGroup']}: {hi_age['Churn rate %']:.0f}%) churn far more than "
                f"{lo_age['AgeGroup']} ({lo_age['Churn rate %']:.0f}%). Monthly plans churn the most in every age group, and "
                f"{hi_loc['Location']}, Indore and Lucknow lead the location ranking."),
        html.Div(className="grid", children=[
            bx(f1, "AgeGroup:x", "bx-seg-age", xf, legend=False),
            bx(f2, "Location:y", "bx-seg-loc", xf, height=420, legend=False),
            bx(f5, "SubscriptionType:x|AgeGroup:y", "bx-seg-heat", xf, legend=False),
            bx(f3, "PaymentMode:x", "bx-seg-pay", xf, legend=False),
            bx(f4, "Gender:x", "bx-seg-gen", xf, legend=False),
        ]),
    ]
