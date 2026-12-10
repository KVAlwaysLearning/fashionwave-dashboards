import dash
from dash import html, dcc, callback, Input, Output, dash_table
import plotly.express as px
from GlowUp.data import budget_plan, PLAN_MULT
from GlowUp.helpers import ACTION_COLORS
from common.ui import chart, page_header, insight, inr, kpi, style, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/glowup/budget-planner", name="Budget planner", order=5, icon="₹")

BASE = budget_plan()
REC = round(BASE["Plan"].sum() / 1e5)          # recommended quarterly budget in lakh
CUR = round(BASE["Current"].sum() / 1e5)

layout = html.Div([
    page_header("Next-quarter budget planner", "Move money from weak formats to proven ones. Based on the full 12 months (sidebar filters don't apply)."),
    html.Div(className="card full", children=[
        html.Div(className="whatif", children=[
            html.Div([html.Label("Quarterly budget (₹ lakh)"),
                      dcc.Slider(id="gu-bp-total", min=20, max=50, step=1, value=REC,
                                 marks={20: "20", CUR: f"{CUR} now", REC: f"{REC} plan", 50: "50"})], style={"flex": 2}),
            html.Div([html.Label("Return on extra spend vs past ROAS"),
                      dcc.Slider(id="gu-bp-eff", min=40, max=100, step=10, value=70, marks={i: f"{i}%" for i in range(40, 101, 20)})],
                     style={"flex": 1}),
        ]),
    ]),
    html.Div(id="gu-bp-out"),
])


@callback(Output("gu-bp-out", "children"), Input("gu-bp-total", "value"), Input("gu-bp-eff", "value"))
def plan(total, eff):
    p = budget_plan(None if total == REC else total * 1e5, (eff or 70) / 100)
    cur_s, cur_r = p["Current"].sum(), p["Current revenue"].sum()
    new_s, new_r = p["Plan"].sum(), p["Expected revenue"].sum()
    cur_roi, new_roi = 100 * (cur_r - cur_s) / cur_s, 100 * (new_r - new_s) / new_s
    cards = html.Div(className="kpi-row", children=[
        kpi("Current quarter (average)", inr(cur_s), f"revenue {inr(cur_r)} · ROI {cur_roi:.0f}%"),
        kpi("Planned budget", inr(new_s), f"{100 * (new_s / cur_s - 1):+.0f}% vs now"),
        kpi("Expected revenue", inr(new_r), f"{100 * (new_r / cur_r - 1):+.0f}% vs now", "good" if new_r >= cur_r else "bad"),
        kpi("Expected ROI", f"{new_roi:.0f}%", f"from {cur_roi:.0f}%", "good" if new_roi > cur_roi else "bad"),
        kpi("Expected profit (revenue − spend)", inr(new_r - new_s), f"now {inr(cur_r - cur_s)}", "good" if new_r - new_s > cur_r - cur_s else "bad"),
    ])
    lc = p.melt(id_vars=["Format", "Action"], value_vars=["Current", "Plan"], var_name="Budget")
    f1 = px.bar(lc, x="value", y="Format", color="Budget", barmode="group", orientation="h",
                color_discrete_map={"Current": "#7FA889", "Plan": "#39FF14"}, title="Current vs planned quarterly spend by format")
    f1.update_xaxes(title=None, tickprefix="₹"); f1.update_yaxes(title=None, autorange="reversed")
    f2 = px.bar(p, x="ROAS", y="Format", orientation="h", color="Action", color_discrete_map=ACTION_COLORS, text_auto=".1f",
                title="Revenue per ₹1 spent (ROAS), last 12 months")
    f2.add_vline(x=1, line_dash="dot", line_color="#FF4F6D"); f2.update_xaxes(title=None); f2.update_yaxes(title=None, autorange="reversed")
    t = p[["Channel", "Format", "ROAS", "Current", "Plan", "Change %", "Action", "Current revenue", "Expected revenue"]].copy()
    t["ROAS"] = t["ROAS"].map(lambda v: f"{v:.2f}×")
    for c in ["Current", "Plan", "Current revenue", "Expected revenue"]:
        t[c] = t[c].map(inr)
    t["Change %"] = t["Change %"].map(lambda v: f"{v:+.0f}%")
    table = html.Div(className="card full", children=[
        html.H3("Recommended allocation"),
        dash_table.DataTable(t.to_dict("records"), [{"name": c, "id": c} for c in t.columns], style_cell=TABLE_CELL, style_header=TABLE_HEADER,
                             style_data_conditional=TABLE_HOVER + [
                                 {"if": {"filter_query": '{Action} = "Scale up"', "column_id": "Action"}, "color": "#39FF14", "fontWeight": "700"},
                                 {"if": {"filter_query": '{Action} = "Cut back"', "column_id": "Action"}, "color": "#FF8296", "fontWeight": "700"}]),
        html.P("Current = 12-month spend ÷ 4. Plan starts from the current spend × "
               + ", ".join(f"{k} {v:g}×" for k, v in PLAN_MULT.items())
               + ". A higher or lower budget is spread over the scale-up formats. Spend up to today's level earns the format's past ROAS; "
                 "extra spend earns that ROAS × the slider value (diminishing returns); cuts remove spend at the past ROAS.",
               className="muted"),
    ])
    return [
        cards,
        insight(f"Shifting money from macro influencers, giveaways, mall pop-ups and college sampling into email, retargeting, micro influencers "
                f"and workshops lifts expected ROI from {cur_roi:.0f}% to {new_roi:.0f}% on a {inr(new_s)} quarter."),
        html.Div(className="grid", children=[chart(style(f1, 420), "half"), chart(style(f2, 420), "half"), table]),
    ]
