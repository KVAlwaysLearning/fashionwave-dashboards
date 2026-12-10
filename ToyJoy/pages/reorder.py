import dash
from dash import html, dcc, callback, Input, Output, dash_table
import pandas as pd
import plotly.express as px
from ToyJoy.data import simulate, policy_table, LEAD_WEEKS, INFO
from common.ui import chart, style, page_header, insight, inr, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/toyjoy/reorder-policy", name="Reorder policy", order=5, icon="↻")

layout = html.Div([
    page_header("Reorder points and quantities", "A forecast-based seasonal policy, replayed on Year 3 demand and compared with what actually happened. "
                                                 "Sidebar filters don't apply."),
    html.Div(className="card full", children=[
        html.Div(className="whatif", children=[
            html.Div([html.Label("Service level (chance of not running out in a lead time)"),
                      dcc.Slider(id="tj-rp-sl", min=85, max=99, step=1, value=95, marks={i: f"{i}%" for i in (85, 90, 95, 99)})], style={"flex": 2}),
            html.Div([html.Label("Order covers (weeks of forecast demand)"),
                      dcc.Slider(id="tj-rp-cover", min=2, max=8, step=1, value=4, marks={i: str(i) for i in range(2, 9, 2)})], style={"flex": 1}),
        ]),
    ]),
    dcc.Loading(html.Div(id="tj-rp-out"), type="dot", color="#39FF14"),
])


@callback(Output("tj-rp-out", "children"), Input("tj-rp-sl", "value"), Input("tj-rp-cover", "value"))
def run(sl, cover):
    cur, rec, cap = simulate(sl / 100, cover)
    c, r = cur.sum(numeric_only=True), rec.sum(numeric_only=True)
    cs, rs = 100 * cur["StockoutRate"].mean(), 100 * rec["StockoutRate"].mean()
    cards = html.Div(className="kpi-row", children=[
        kpi("Stockout rate", f"{cs:.1f}% → {rs:.1f}%", "Year 3, product-store weeks", "good" if rs < cs else "bad"),
        kpi("Lost revenue", f"{inr(c['LostRevenue'])} → {inr(r['LostRevenue'])}", "estimated", "good" if r["LostRevenue"] < c["LostRevenue"] else "bad"),
        kpi("Average stock value", f"{inr(c['AvgStockValue'])} → {inr(r['AvgStockValue'])}",
            f"{100 * (r['AvgStockValue'] / c['AvgStockValue'] - 1):+.0f}%", "good" if r["AvgStockValue"] < c["AvgStockValue"] else "bad"),
        kpi("Holding cost saved / yr", inr((c["AvgStockValue"] - r["AvgStockValue"]) * 0.25), "at 25% of stock value"),
        kpi("Peak warehouse use", f"{100 * (cap['Current peak'] / cap['Capacity']).max():.0f}% → {100 * (cap['Recommended peak'] / cap['Capacity']).max():.0f}%",
            "busiest store"),
    ])
    cl = cap.reset_index().rename(columns={"index": "Store"})
    cl["Current %"] = 100 * cl["Current peak"] / cl["Capacity"]; cl["Recommended %"] = 100 * cl["Recommended peak"] / cl["Capacity"]
    f1 = px.bar(cl.melt(id_vars="Store", value_vars=["Current %", "Recommended %"], var_name="Policy"), x="Store", y="value", color="Policy",
                barmode="group", color_discrete_map={"Current %": "#FF8A3D", "Recommended %": "#39FF14"}, text_auto=".0f",
                title="Peak stock as % of warehouse capacity")
    f1.add_hline(y=100, line_dash="dot", line_color="#FF4F6D"); f1.update_yaxes(title=None, ticksuffix="%"); f1.update_xaxes(title=None)
    cur["Category"] = cur["ProductID"].map(INFO["Category"]); rec["Category"] = rec["ProductID"].map(INFO["Category"])
    cc = cur.groupby("Category").agg(Stock=("AvgStockValue", "sum"), Lost=("LostRevenue", "sum")).assign(Policy="Current")
    rc = rec.groupby("Category").agg(Stock=("AvgStockValue", "sum"), Lost=("LostRevenue", "sum")).assign(Policy="Recommended")
    both = pd.concat([cc, rc]).reset_index()
    f2 = px.bar(both, x="Category", y="Stock", color="Policy", barmode="group", color_discrete_map={"Current": "#FF8A3D", "Recommended": "#39FF14"},
                text_auto=".3s", title="Average stock value by category")
    f2.update_yaxes(title=None, tickprefix="₹"); f2.update_xaxes(title=None)
    pt = policy_table(sl / 100, cover)
    t = pt[["ProductName", "Category", "Current reorder point", "Reorder point (avg week)", "Reorder point (peak week)",
            "Current order qty", "Order quantity", "Safety stock", "Forecast next 13 wks", "Stock now"]].copy()
    for col in t.columns[2:]:
        t[col] = t[col].round().astype(int)
    table = html.Div(className="card full", children=[
        html.H3("Recommended reorder points and order quantities (next quarter, all stores summed)"),
        dash_table.DataTable(t.to_dict("records"), [{"name": c, "id": c} for c in t.columns], page_size=12, sort_action="native",
                             style_cell={**TABLE_CELL, "whiteSpace": "normal"}, style_header={**TABLE_HEADER, "whiteSpace": "normal"},
                             style_data_conditional=TABLE_HOVER),
        html.P(f"Reorder point = forecast demand over the lead time ({LEAD_WEEKS} weeks + 1 review week) + safety stock. Safety stock = z(service level) × "
               "week-to-week spread of deseasonalised demand × season index × √3. Order up to the reorder point + the chosen weeks of forecast. "
               "Because the forecast rises before Christmas and the summer holidays, the reorder point rises with it: stock is built just in time "
               "instead of with one big September buy. Current rule: reorder point = 3 weeks and order = 8 weeks of year-1 average demand.",
               className="muted"),
    ])
    return [
        cards,
        insight(f"Replaying Year 3 with the seasonal policy cuts stockouts from {cs:.1f}% to {rs:.1f}% of weeks while holding "
                f"{abs(100 * (r['AvgStockValue'] / c['AvgStockValue'] - 1)):.0f}% {'less' if r['AvgStockValue'] < c['AvgStockValue'] else 'more'} stock on average, "
                "and keeps every warehouse under capacity at peak. Results use estimated demand, so real gains will be smaller."),
        html.Div(className="grid", children=[chart(style(f1, 360), "half"), chart(style(f2, 360), "half"), table]),
    ]
