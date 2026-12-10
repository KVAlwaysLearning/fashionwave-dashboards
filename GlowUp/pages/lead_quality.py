import dash
from dash import html, callback, Output, dash_table
import plotly.express as px
import plotly.graph_objects as go
from GlowUp.shell import FILTERS
from GlowUp.data import summary
from GlowUp.helpers import gu, data, CH_COLORS
from common.ui import chart, style, page_header, insight, empty_figure, inr, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/glowup/lead-quality", name="High leads, low conversion", order=3, icon="⚠")

WHY = {
    "Giveaway contest": "Entrants join for the free prize, not to buy; low purchase intent",
    "Macro influencer": "Huge, broad audience that doesn't match the skincare buyer; leads are curious followers",
    "College fest sampling": "Free samples to students with low budgets; sign-ups are easy, purchases are not",
    "Mall pop-up": "Walk-in sign-ups for freebies; no follow-up offer after the event",
}

layout = html.Div([
    page_header("High leads, low conversion", "Campaigns that brought in many leads but few paying customers, and why."),
    html.Div(id="gu-lq-body"),
])


@callback(Output("gu-lq-body", "children"), *FILTERS)
def update(start, end, chans, prods, xf):
    base, d, D = data(start, end, chans, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    s = D("Campaign", "LeadQuality")
    f1 = px.scatter(s, x="LeadsGenerated", y="Conv rate %", color="LeadQuality", size="Spend", size_max=30,
                    log_x=True, color_discrete_map={"Normal": "#39FF14", "High leads, low conversion": "#FF4F6D"},
                    hover_name="CampaignName", hover_data=["Channel"], custom_data=["CampaignName"],
                    title="Leads vs conversion rate per campaign (bubble = spend)")
    f1.add_hline(y=5, line_dash="dot", line_color="#FF4F6D")
    f1.add_vline(x=d["LeadsGenerated"].median(), line_dash="dot", line_color="#7FA889")
    f1.update_xaxes(title="Leads generated (log)"); f1.update_yaxes(title="Conversion rate", ticksuffix="%")
    fm = summary(D("Format"), ["Channel", "Format"]).sort_values("Leads")
    lc = fm.melt(id_vars="Format", value_vars=["Leads", "Conversions"], var_name="Measure")
    f2 = px.bar(lc, x="value", y="Format", color="Measure", barmode="group", orientation="h", log_x=True,
                color_discrete_map={"Leads": "#00D1FF", "Conversions": "#39FF14"}, title="Leads vs conversions by format (log scale)")
    f2.update_xaxes(title=None); f2.update_yaxes(title=None)
    q = D("LeadQuality").groupby("LeadQuality").agg(Spend=("Spend", "sum"), Leads=("LeadsGenerated", "sum"),
                                                     Conversions=("Conversions", "sum"), Revenue=("RevenueGenerated", "sum")).reset_index()
    q["Share of leads %"] = 100 * q["Leads"] / q["Leads"].sum()
    q["Share of conversions %"] = 100 * q["Conversions"] / q["Conversions"].sum()
    ql = q.melt(id_vars="LeadQuality", value_vars=["Share of leads %", "Share of conversions %"], var_name="Measure")
    f3 = px.bar(ql, x="LeadQuality", y="value", color="Measure", barmode="group", text_auto=".0f",
                color_discrete_map={"Share of leads %": "#00D1FF", "Share of conversions %": "#39FF14"},
                title="Lead traps: share of leads vs share of customers")
    f3.update_xaxes(title=None); f3.update_yaxes(title=None, ticksuffix="%")
    # funnel for digital channels
    dig = D("Channel")[lambda x: x["Mode"] == "Digital"]
    fig = go.Figure()
    for ch, g in dig.groupby("Channel"):
        vals = [g["Impressions"].sum(), g["Clicks"].sum(), g["LeadsGenerated"].sum(), g["Conversions"].sum()]
        fig.add_bar(name=ch, x=["Impressions", "Clicks", "Leads", "Conversions"], y=vals, marker_color=CH_COLORS[ch],
                    text=[f"{v/1e6:.1f}M" if v >= 1e6 else f"{v/1e3:.0f}K" if v >= 1e3 else f"{v:.0f}" for v in vals])
    fig.update_layout(barmode="group", title="Digital funnel by channel (log scale)")
    fig.update_yaxes(type="log", title=None)
    traps = d[d["LeadTrap"]].sort_values("LeadsGenerated", ascending=False)
    t = traps[["CampaignName", "Channel", "Spend", "LeadsGenerated", "Conversions", "Conv rate %", "ROI %", "Format"]].copy()
    t["Why"] = t["Format"].map(WHY).fillna("Low-intent audience")
    t["Spend"] = t["Spend"].map(inr); t["Conv rate %"] = t["Conv rate %"].map(lambda v: f"{v:.1f}%")
    t["ROI %"] = t["ROI %"].map(lambda v: f"{v:.0f}%"); t["LeadsGenerated"] = t["LeadsGenerated"].map(lambda v: f"{v:,}")
    t = t.drop(columns="Format").rename(columns={"LeadsGenerated": "Leads"})
    table = html.Div(className="card full", children=[
        html.H3(f"Campaigns with high leads and low conversion ({len(t)})"),
        dash_table.DataTable(t.to_dict("records"), [{"name": c, "id": c} for c in t.columns], page_size=10,
                             style_cell={**TABLE_CELL, "whiteSpace": "normal"}, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
        html.P("Rule: more leads than the median campaign and a lead-to-customer rate under 5%.", className="muted"),
    ]) if len(t) else html.Div()
    qq = q.set_index("LeadQuality")
    msg = (f"{len(traps)} campaigns produced {qq.loc['High leads, low conversion', 'Share of leads %']:.0f}% of all leads but only "
           f"{qq.loc['High leads, low conversion', 'Share of conversions %']:.0f}% of customers. They are giveaways, macro-influencer posts, "
           f"college sampling and mall pop-ups: formats that attract people who want something free, not people ready to buy."
           if "High leads, low conversion" in qq.index else "No high-lead, low-conversion campaigns match these filters.")
    return [
        insight(msg),
        html.Div(className="grid", children=[
            gu(f1, "Campaign:c0", "gu-lq-scatter", xf, "full", 440),
            gu(f2, "Format:y", "gu-lq-format", xf, height=420),
            gu(f3, "LeadQuality:x", "gu-lq-share", xf, height=420),
            chart(style(fig, 360), "full"),
            table,
        ]),
    ]
