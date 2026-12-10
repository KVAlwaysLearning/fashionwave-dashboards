import dash
from dash import html, callback, Output, dash_table
import plotly.express as px
from TastyBites.shell import FILTERS
from TastyBites.data import by_product
from TastyBites.helpers import tb, data, QUAD_COLORS
from common.ui import chart, page_header, insight, empty_figure, inr, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/tastybites/high-sellers-low-profit", name="High sellers, low profit", order=2, icon="⚠")

layout = html.Div([
    page_header("High sellers, low profit", "Products that sell a lot but contribute very little to profit (\"volume traps\")."),
    html.Div(id="tb-vol-body"),
])


@callback(Output("tb-vol-body", "children"), *FILTERS)
def update(start, end, cats, prods, xf):
    base, d, D = data(start, end, cats, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    p = by_product(D("ProductName", "Quadrant"))
    p["Gap"] = p["Units share %"] - p["Profit share %"]
    s = p.sort_values("Units share %").tail(14)
    long = s.melt(id_vars=["ProductName"], value_vars=["Units share %", "Profit share %"], var_name="Measure")
    f1 = px.bar(long, x="value", y="ProductName", color="Measure", barmode="group", orientation="h",
                color_discrete_map={"Units share %": "#00D1FF", "Profit share %": "#39FF14"},
                title="Share of units sold vs share of profit (top 14 sellers)")
    f1.update_xaxes(title=None, ticksuffix="%"); f1.update_yaxes(title=None)
    q = by_product(D("Quadrant")).groupby("Quadrant").agg(Units=("Units", "sum"), Profit=("Profit", "sum")).reset_index()
    f2 = px.pie(q, names="Quadrant", values="Profit", hole=0.55, color="Quadrant", color_discrete_map=QUAD_COLORS,
                title="Share of profit by product group")
    f3 = px.pie(q, names="Quadrant", values="Units", hole=0.55, color="Quadrant", color_discrete_map=QUAD_COLORS,
                title="Share of units sold by product group")
    traps = p[p["Quadrant"] == "Volume traps"].sort_values("Units", ascending=False)
    t = traps[["ProductName", "Units share %", "Profit share %", "Margin %", "AvgDiscount", "DiscountGiven"]].copy()
    for c in ["Units share %", "Profit share %", "Margin %"]:
        t[c] = t[c].map(lambda v: f"{v:.1f}%")
    t["AvgDiscount"] = t["AvgDiscount"].map(lambda v: f"{v:.1f}%"); t["DiscountGiven"] = t["DiscountGiven"].map(inr)
    t.columns = ["Product", "Units share", "Profit share", "Margin", "Avg discount", "Profit lost to discounts"]
    table = html.Div(className="card full", children=[
        html.H3("Volume traps: sell a lot, earn little"),
        dash_table.DataTable(t.to_dict("records"), [{"name": c, "id": c} for c in t.columns],
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
    ])
    qq = q.set_index("Quadrant")
    vt_u = 100 * qq.loc["Volume traps", "Units"] / qq["Units"].sum() if "Volume traps" in qq.index else 0
    vt_p = 100 * qq.loc["Volume traps", "Profit"] / qq["Profit"].sum() if "Volume traps" in qq.index else 0
    cards = html.Div(className="kpi-row", children=[
        kpi("Volume traps: units", f"{vt_u:.0f}%", "of all units sold"),
        kpi("Volume traps: profit", f"{vt_p:.0f}%", "of total profit", "bad"),
        kpi("Biggest gap", p.loc[p["Gap"].idxmax(), "ProductName"] if len(p) else "–",
            f"{p['Gap'].max():.1f} pts more units than profit share" if len(p) else "", "bad"),
    ])
    return [
        cards,
        insight(f"Volume traps account for {vt_u:.0f}% of units sold but only {vt_p:.0f}% of profit. French Fries, Cola, Veg Burger and "
                "Chicken Biryani are bought often, carry thin margins and are discounted more than most items."),
        html.Div(className="grid", children=[
            tb(f1, "ProductName:y", "tb-vol-gap", xf, "full", 460),
            tb(f3, "Quadrant:label", "tb-vol-units", xf), tb(f2, "Quadrant:label", "tb-vol-profit", xf),
            table,
        ]),
    ]
