import dash
from dash import html, callback, Output, dash_table
import plotly.express as px
from GlowUp.shell import FILTERS
from GlowUp.data import summary
from GlowUp.helpers import gu, data, CH_COLORS
from common.ui import chart, page_header, insight, empty_figure, inr, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/glowup/channels", name="Channel effectiveness", order=2, icon="◈")

layout = html.Div([
    page_header("Channel effectiveness", "Conversions, cost per acquisition and engagement by channel and campaign format."),
    html.Div(id="gu-ch-body"),
])


@callback(Output("gu-ch-body", "children"), *FILTERS)
def update(start, end, chans, prods, xf):
    base, d, D = data(start, end, chans, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    c = summary(D("Channel"), "Channel")
    f1 = px.bar(c.sort_values("Conversions", ascending=False), x="Channel", y="Conversions", color="Channel",
                color_discrete_map=CH_COLORS, text_auto=",", title="Conversions by channel")
    f1.update_yaxes(title=None); f1.update_xaxes(title=None)
    f2 = px.bar(c.sort_values("CPA"), x="Channel", y="CPA", color="Channel", color_discrete_map=CH_COLORS, text_auto=".0f",
                title="Cost per acquisition by channel (lower is better)")
    f2.update_yaxes(title=None, tickprefix="₹"); f2.update_xaxes(title=None)
    fm = summary(D("Format"), ["Channel", "Format"])
    f3 = px.scatter(fm, x="CPA", y="Conv rate %", size="Spend", color="Channel", text="Format", custom_data=["Format"],
                    color_discrete_map=CH_COLORS, size_max=45, title="Format: cost per acquisition vs lead-to-sale rate (bubble = spend)")
    f3.update_traces(textposition="top center", textfont_size=10)
    f3.update_xaxes(title="Cost per acquisition (₹)"); f3.update_yaxes(title="Conversion rate", ticksuffix="%")
    dg = fm.dropna(subset=["CTR %"]).query("Impressions > 0").sort_values("CTR %")
    f4 = px.bar(dg, x="CTR %", y="Format", orientation="h", color="Channel", color_discrete_map=CH_COLORS, text_auto=".2f",
                title="Click-through rate by digital format")
    f4.update_xaxes(title=None, ticksuffix="%"); f4.update_yaxes(title=None, categoryorder="total ascending")
    t = c[["Channel", "Campaigns", "Spend", "Revenue", "ROI %", "Leads", "Conversions", "Conv rate %", "CPA", "CPL", "CTR %"]].copy()
    for col in ["Spend", "Revenue", "CPA", "CPL"]:
        t[col] = t[col].map(inr)
    for col in ["ROI %", "Conv rate %"]:
        t[col] = t[col].map(lambda v: f"{v:.1f}%")
    t["CTR %"] = t["CTR %"].map(lambda v: f"{v:.2f}%" if v == v else "n/a (offline)")
    t["Leads"] = t["Leads"].map(lambda v: f"{int(v):,}"); t["Conversions"] = t["Conversions"].map(lambda v: f"{int(v):,}")
    table = html.Div(className="card full", children=[
        html.H3("Channel scorecard"),
        dash_table.DataTable(t.to_dict("records"), [{"name": x, "id": x} for x in t.columns],
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
    ])
    cc = c.set_index("Channel")
    most, cheap = cc["Conversions"].idxmax(), cc["CPA"].idxmin()
    return [
        insight(f"{most} brings the most conversions ({int(cc.loc[most, 'Conversions']):,}), but {cheap} wins each customer for just "
                f"{inr(cc.loc[cheap, 'CPA'])}, against {inr(cc['CPA'].max())} for {cc['CPA'].idxmax()}. Within channels, format matters more "
                f"than channel: micro influencers and retargeting ads beat macro influencers and broad prospecting by a wide margin."),
        html.Div(className="grid", children=[
            gu(f1, "Channel:x", "gu-ch-conv", xf, legend=False),
            gu(f2, "Channel:x", "gu-ch-cpa", xf, legend=False),
            gu(f3, "Format:c0", "gu-ch-format", xf, "full", 440),
            gu(f4, "Format:y", "gu-ch-ctr", xf, "full", 340),
            table,
        ]),
    ]
