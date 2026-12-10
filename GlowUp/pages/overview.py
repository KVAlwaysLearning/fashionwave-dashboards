import dash
from dash import html, callback, Output
import plotly.express as px
from GlowUp.shell import FILTERS
from GlowUp.data import kpis, summary
from GlowUp.helpers import gu, data, CH_COLORS
from common.ui import kpi, chart, inr, page_header, insight, empty_figure

dash.register_page(__name__, path="/glowup", name="Overview", order=0, icon="◎")

layout = html.Div([
    page_header("Marketing ROI overview", "Spend, revenue, ROI and cost per acquisition across all GlowUp campaigns (last 12 months)."),
    html.Div(id="gu-ov-body"),
])


@callback(Output("gu-ov-body", "children"), *FILTERS)
def update(start, end, chans, prods, xf):
    base, d, D = data(start, end, chans, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    k = kpis(d)
    cards = html.Div(className="kpi-row", children=[
        kpi("Campaign spend", inr(k["spend"]), f"{k['campaigns']} campaigns"),
        kpi("Revenue generated", inr(k["revenue"]), f"ROAS {k['roas']:.2f}×"),
        kpi("ROI", f"{k['roi']:.0f}%", "(revenue − spend) ÷ spend", "good" if k["roi"] > 0 else "bad"),
        kpi("Conversions", f"{k['conversions']:,}", f"{k['conv_rate']:.1f}% of {k['leads']:,} leads"),
        kpi("Cost per acquisition", inr(k["cpa"]), f"cost per lead {inr(k['cpl'])}"),
        kpi("Loss-making campaigns", f"{k['loss_campaigns']}", f"{inr(k['loss_spend'])} spent on them", "bad" if k["loss_campaigns"] else "good"),
    ])
    m = D("Month").groupby("Month")[["Spend", "RevenueGenerated"]].sum().reset_index().rename(columns={"RevenueGenerated": "Revenue"})
    f1 = px.line(m, x="Month", y=["Spend", "Revenue"], markers=True, title="Monthly spend and revenue (by campaign start month)",
                 color_discrete_map={"Spend": "#FF4FD8", "Revenue": "#39FF14"})
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    c = summary(D("Channel"), "Channel")
    f2 = px.bar(c.sort_values("ROI %", ascending=False), x="Channel", y="ROI %", color="Channel", color_discrete_map=CH_COLORS,
                text_auto=".0f", title="ROI by channel")
    f2.update_yaxes(title=None, ticksuffix="%"); f2.update_xaxes(title=None)
    sl = c.melt(id_vars="Channel", value_vars=["Spend share %", "Revenue share %"], var_name="Measure")
    f3 = px.bar(sl, x="Channel", y="value", color="Measure", barmode="group", text_auto=".0f",
                color_discrete_map={"Spend share %": "#FF4FD8", "Revenue share %": "#39FF14"},
                title="Share of spend vs share of revenue")
    f3.update_yaxes(title=None, ticksuffix="%"); f3.update_xaxes(title=None)
    f4 = px.pie(c, names="Channel", values="Spend", hole=0.55, color="Channel", color_discrete_map=CH_COLORS,
                title="Where the budget went")
    cc = c.set_index("Channel")
    best, big = cc["ROI %"].idxmax(), cc["Spend"].idxmax()
    return [
        cards,
        insight(f"{best} has the best ROI ({cc.loc[best, 'ROI %']:.0f}%) on only {cc.loc[best, 'Spend share %']:.0f}% of the budget, "
                f"while {big} takes {cc.loc[big, 'Spend share %']:.0f}% of spend at {cc.loc[big, 'ROI %']:.0f}% ROI. "
                f"Overall every ₹1 spent brought back ₹{k['roas']:.2f}."),
        html.Div(className="grid", children=[
            gu(f1, "Month:x", "gu-ov-month", xf, "full", 340),
            gu(f2, "Channel:x", "gu-ov-roi", xf, legend=False),
            gu(f3, "Channel:x", "gu-ov-share", xf),
            gu(f4, "Channel:label", "gu-ov-pie", xf),
            html.Div(className="card half", children=[
                html.H3("How the KPIs are defined"),
                html.Ul([
                    html.Li("ROI % = (Revenue − Spend) ÷ Spend × 100. ROAS = Revenue ÷ Spend."),
                    html.Li("Cost per acquisition (CPA) = Spend ÷ Conversions. Cost per lead (CPL) = Spend ÷ Leads."),
                    html.Li("Conversion rate = Conversions ÷ Leads. CTR = Clicks ÷ Impressions (digital campaigns only)."),
                    html.Li("Campaigns are assigned to the month they start in."),
                    html.Li("Revenue is as attributed to each campaign in the data; overlaps between campaigns are not adjusted."),
                ]),
            ]),
        ]),
    ]
