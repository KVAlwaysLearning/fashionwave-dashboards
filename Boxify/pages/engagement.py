import dash
from dash import html, callback, Output
import numpy as np
import plotly.express as px
from Boxify.shell import FILTERS
from Boxify.helpers import bx, data, rate_by, STATUS_COLORS
from common.ui import chart, page_header, insight, empty_figure, kpi, style

dash.register_page(__name__, path="/boxify/engagement", name="Engagement & churn", order=2, icon="◐")

layout = html.Div([
    page_header("Engagement and churn", "How a subscriber's engagement score relates to whether they stay or cancel."),
    html.Div(id="bx-eng-body"),
])


@callback(Output("bx-eng-body", "children"), *FILTERS)
def update(start, end, subs, locs, xf):
    base, d, D = data(start, end, subs, locs, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    g = rate_by(D("EngagementBand"), "EngagementBand")
    act, ch = d[~d.Churned], d[d.Churned]
    corr = np.corrcoef(d["EngagementScore"], d["Churned"].astype(int))[0, 1] if d["Churned"].nunique() > 1 else 0
    cards = html.Div(className="kpi-row", children=[
        kpi("Avg engagement: active", f"{act['EngagementScore'].mean():.0f}" if len(act) else "–", "score out of 100", "good"),
        kpi("Avg engagement: churned", f"{ch['EngagementScore'].mean():.0f}" if len(ch) else "–", "score out of 100", "bad"),
        kpi("Engaged subscribers", f"{100*(d['EngagementScore']>60).mean():.0f}%", "score above 60"),
        kpi("Correlation with churn", f"{corr:.2f}", "engagement vs churned (−1 to 1)", "bad" if corr < -0.3 else "neutral"),
    ])
    f1 = px.bar(g, x="EngagementBand", y="Churn rate %", text_auto=".0f", title="Churn rate by engagement level")
    f1.update_traces(marker_color="#39FF14"); f1.update_yaxes(title=None, ticksuffix="%"); f1.update_xaxes(title=None)
    hist = D("EngagementBand").copy()
    hist["Bin"] = (hist["EngagementScore"] // 5 * 5).clip(upper=95)
    hb = hist.groupby(["Bin", "Status"]).size().reset_index(name="Subscribers")
    f2 = px.bar(hb, x="Bin", y="Subscribers", color="Status", barmode="overlay", color_discrete_map=STATUS_COLORS,
                opacity=0.75, custom_data=["Status"], title="Engagement score distribution: active vs churned")
    f2.update_xaxes(title="Engagement score"); f2.update_yaxes(title=None)
    f3 = px.bar(g, x="EngagementBand", y="Tenure", text_auto=".1f", title="Average months subscribed by engagement level")
    f3.update_traces(marker_color="#00FFA3"); f3.update_yaxes(title=None, ticksuffix=" mo"); f3.update_xaxes(title=None)
    pe = D("EngagementBand", "SubscriptionType").groupby(["SubscriptionType", "EngagementBand"]).Churned.mean().reset_index()
    pe["Churn rate %"] = 100 * pe["Churned"]
    from Boxify.helpers import ORDER, PLAN_COLORS
    import pandas as pd
    pe["EngagementBand"] = pd.Categorical(pe["EngagementBand"], ORDER["EngagementBand"], ordered=True)
    pe = pe.sort_values("EngagementBand"); pe["EngagementBand"] = pe["EngagementBand"].astype(str)
    f4 = px.line(pe, x="EngagementBand", y="Churn rate %", color="SubscriptionType", markers=True, custom_data=["SubscriptionType"],
                 color_discrete_map=PLAN_COLORS, title="Churn rate by engagement level and plan")
    f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    lo, hi = g.iloc[0], g.iloc[-1]
    return [
        cards,
        insight(f"Engagement is the strongest churn signal: {lo['Churn rate %']:.0f}% of subscribers with a "
                f"{lo['EngagementBand'].split(' (')[0].lower()} score cancelled, against {hi['Churn rate %']:.0f}% with a "
                f"{hi['EngagementBand'].split(' (')[0].lower()} score. A falling engagement score is an early warning."),
        html.Div(className="grid", children=[
            bx(f1, "EngagementBand:x", "bx-eng-rate", xf, legend=False),
            bx(f2, "Status:c0", "bx-eng-hist", xf),
            bx(f3, "EngagementBand:x", "bx-eng-tenure", xf, legend=False),
            bx(f4, "EngagementBand:x|SubscriptionType:c0", "bx-eng-plan", xf),
        ]),
    ]
