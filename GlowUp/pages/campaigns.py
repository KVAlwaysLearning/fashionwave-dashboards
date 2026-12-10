import dash
from dash import html, callback, Output, dash_table
import numpy as np
import plotly.express as px
from GlowUp.shell import FILTERS
from GlowUp.data import summary, ROI_BANDS
from GlowUp.helpers import gu, data, CH_COLORS, BAND_COLORS
from common.ui import chart, page_header, insight, empty_figure, inr, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/glowup/campaigns", name="Campaign ROI", order=1, icon="▤")

layout = html.Div([
    page_header("Campaign ROI", "Which campaigns delivered the highest and lowest return on investment."),
    html.Div(id="gu-cp-body"),
])


def short(name):
    t, p, f = name.split(" | ")
    return f"{f} · {p} · {t}"


@callback(Output("gu-cp-body", "children"), *FILTERS)
def update(start, end, chans, prods, xf):
    base, d, D = data(start, end, chans, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    a = D("Campaign").copy()
    a["Label"] = a["CampaignID"] + " " + a["CampaignName"].map(short)
    top = a.sort_values("ROI %").tail(10)
    f1 = px.bar(top, x="ROI %", y="Label", orientation="h", color="Channel", color_discrete_map=CH_COLORS, text_auto=".0f",
                custom_data=["CampaignName"], title="Top 10 campaigns by ROI")
    f1.update_layout(barmode="relative")
    f1.update_xaxes(title=None, ticksuffix="%"); f1.update_yaxes(title=None, tickfont=dict(size=10), categoryorder="total ascending")
    bot = a.sort_values("ROI %").head(10)
    f2 = px.bar(bot, x="ROI %", y="Label", orientation="h", color="Channel", color_discrete_map=CH_COLORS, text_auto=".0f",
                custom_data=["CampaignName"], title="Bottom 10 campaigns by ROI")
    f2.update_layout(barmode="relative")
    f2.update_xaxes(title=None, ticksuffix="%"); f2.update_yaxes(title=None, tickfont=dict(size=10), categoryorder="total descending")
    s = D("Campaign", "Channel")
    f3 = px.scatter(s, x="Spend", y="RevenueGenerated", color="Channel", size="Conversions", size_max=30, log_x=True, log_y=True,
                    color_discrete_map=CH_COLORS, hover_name="CampaignName", custom_data=["CampaignName"],
                    title="Spend vs revenue per campaign (log scale; dotted line = break-even)")
    lo, hi = s["Spend"].min() * 0.8, s["Spend"].max() * 1.2
    f3.add_scatter(x=[lo, hi], y=[lo, hi], mode="lines", line=dict(dash="dot", color="#FF4F6D"), name="Break-even", hoverinfo="skip")
    f3.update_xaxes(title="Spend (₹)"); f3.update_yaxes(title="Revenue (₹)")
    fm = summary(D("Format"), ["Channel", "Format"]).sort_values("ROI %")
    f4 = px.bar(fm, x="ROI %", y="Format", orientation="h", color="Channel", color_discrete_map=CH_COLORS, text_auto=".0f",
                title="ROI by campaign format")
    f4.update_xaxes(title=None, ticksuffix="%"); f4.update_yaxes(title=None, categoryorder="total ascending")
    b = D("ROIBand").groupby("ROIBand").agg(Campaigns=("CampaignID", "size"), Spend=("Spend", "sum")).reindex(ROI_BANDS).dropna().reset_index()
    f5 = px.pie(b, names="ROIBand", values="Spend", hole=0.55, color="ROIBand", color_discrete_map=BAND_COLORS,
                title="Budget by ROI band")
    t = d.sort_values("ROI %", ascending=False)[["CampaignID", "CampaignName", "Channel", "Spend", "RevenueGenerated", "Conversions", "ROI %", "CPA"]].copy()
    t["Spend"] = t["Spend"].map(inr); t["RevenueGenerated"] = t["RevenueGenerated"].map(inr)
    t["ROI %"] = t["ROI %"].map(lambda v: f"{v:.0f}%"); t["CPA"] = t["CPA"].map(lambda v: inr(v) if np.isfinite(v) else "–")
    t = t.rename(columns={"RevenueGenerated": "Revenue"})
    table = html.Div(className="card full", children=[
        html.H3("All campaigns ranked by ROI"),
        dash_table.DataTable(t.to_dict("records"), [{"name": c, "id": c} for c in t.columns], page_size=12, sort_action="native",
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER + [
                                 {"if": {"filter_query": '{ROI %} contains "-"', "column_id": "ROI %"}, "color": "#FF8296", "fontWeight": "700"}]),
    ])
    best = d.loc[d["ROI %"].idxmax()]; worst = d.loc[d["ROI %"].idxmin()]
    loss = d[d["ROI %"] < 0]
    return [
        insight(f"Best: {short(best['CampaignName'])} at {best['ROI %']:.0f}% ROI. Worst: {short(worst['CampaignName'])} at "
                f"{worst['ROI %']:.0f}%. " + (f"{len(loss)} of {len(d)} campaigns lost money, and they used {inr(loss['Spend'].sum())} "
                f"({100 * loss['Spend'].sum() / d['Spend'].sum():.0f}% of spend)." if len(loss) else f"None of these {len(d)} campaigns lost money.")),
        html.Div(className="grid", children=[
            gu(f1, "Campaign:c0", "gu-cp-top", xf, height=400),
            gu(f2, "Campaign:c0", "gu-cp-bot", xf, height=400),
            gu(f3, "Campaign:c0", "gu-cp-scatter", xf, "full", 440),
            gu(f4, "Format:y", "gu-cp-format", xf, height=400),
            gu(f5, "ROIBand:label", "gu-cp-band", xf, height=400),
            table,
        ]),
    ]
