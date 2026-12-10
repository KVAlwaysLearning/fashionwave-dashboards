import dash
from dash import html, callback, Output, dash_table
import plotly.express as px
from ToyJoy.shell import FILTERS
from ToyJoy.data import by_product, kpis
from ToyJoy.helpers import tj, data, CAT_COLORS, SEASON_COLORS
from common.ui import chart, page_header, insight, empty_figure, inr, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/toyjoy/stockouts", name="Stockouts & lost sales", order=2, icon="⚠")

layout = html.Div([
    page_header("Stockouts and lost sales", "Which products run out, when, and how much revenue is lost."),
    html.Div(id="tj-so-body"),
])


@callback(Output("tj-so-body", "children"), *FILTERS)
def update(start, end, cats, stores, xf):
    base, d, D = data(start, end, cats, stores, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    k = kpis(d)
    cards = html.Div(className="kpi-row", children=[
        kpi("Stockout weeks", f"{int(d['Stockout'].sum()):,}", f"{k['stockout_rate']:.1f}% of product-store weeks", "bad"),
        kpi("Lost units (est.)", f"{k['lost_units']:,.0f}", "demand not met"),
        kpi("Lost revenue (est.)", inr(k["lost_revenue"]), f"gross profit lost {inr(k['lost_profit'])}", "bad"),
        kpi("Products affected", f"{d.loc[d['Stockout'], 'ProductName'].nunique()}", f"of {d['ProductName'].nunique()}"),
    ])
    p = by_product(D("Product"))
    top = p.sort_values("LostRevenue").tail(12)
    f1 = px.bar(top, x="LostRevenue", y="ProductName", orientation="h", color="Category", color_discrete_map=CAT_COLORS, text_auto=".3s",
                title="Estimated lost revenue from stockouts (top 12)")
    f1.update_xaxes(title=None, tickprefix="₹"); f1.update_yaxes(title=None, categoryorder="total ascending")
    so = D("Product").copy()
    s = so.groupby(["ProductName", "Season"])["Stockout"].mean().mul(100).rename("Stockout %").reset_index()
    worst = p.sort_values("Stockout %").tail(8)["ProductName"]
    s = s[s["ProductName"].isin(worst) & (s.groupby("Season")["Stockout %"].transform("max") > 0.5)]
    f2 = px.bar(s, x="Stockout %", y="ProductName", color="Season", barmode="group", orientation="h", color_discrete_map=SEASON_COLORS,
                custom_data=["Season"], title="Stockout rate by season for the 8 most stockout-prone products")
    f2.update_xaxes(title=None, ticksuffix="%"); f2.update_yaxes(title=None, tickfont=dict(size=10))
    m = D("Month").groupby("Month").agg(Lost=("LostRevenue", "sum"), Rate=("Stockout", "mean")).reset_index()
    f3 = px.bar(m, x="Month", y="Lost", title="Estimated lost revenue by month")
    f3.update_traces(marker_color="#FF4F6D"); f3.update_yaxes(title=None, tickprefix="₹"); f3.update_xaxes(title=None)
    st = D("Store").groupby("StoreID").agg(rate=("Stockout", "mean"), lost=("LostRevenue", "sum")).reset_index()
    st["Stockout %"] = 100 * st["rate"]
    f4 = px.bar(st.sort_values("Stockout %"), x="Stockout %", y="StoreID", orientation="h", text_auto=".1f", title="Stockout rate by store")
    f4.update_traces(marker_color="#FF8A3D"); f4.update_xaxes(title=None, ticksuffix="%"); f4.update_yaxes(title=None)
    t = p.sort_values("LostRevenue", ascending=False).head(10)[["ProductName", "Category", "Stockout %", "LostUnits", "LostRevenue", "Turnover"]].copy()
    t["Stockout %"] = t["Stockout %"].map(lambda v: f"{v:.1f}%"); t["LostUnits"] = t["LostUnits"].round().astype(int)
    t["LostRevenue"] = t["LostRevenue"].map(inr); t["Turnover"] = t["Turnover"].map(lambda v: f"{v:.1f}×")
    table = html.Div(className="card full", children=[
        html.H3("Products losing the most sales"),
        dash_table.DataTable(t.to_dict("records"), [{"name": c, "id": c} for c in t.columns],
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
        html.P("Lost sales are estimated: in a stockout week, expected sales = the average of in-stock weeks for the same product, store, "
               "season and year.", className="muted"),
    ])
    lead = p.sort_values("LostRevenue").iloc[-1]
    return [
        cards,
        insight(f"{lead['ProductName']} lost the most ({inr(lead['LostRevenue'])}, out of stock {lead['Stockout %']:.1f}% of weeks). Growing lines "
                "(Cricket Strategy game, 3D STEM Robot puzzle, Galaxy Rangers) still get year-1 order sizes. Stockouts spike in the summer holidays "
                "(no pre-season buy, and getting worse each year) and hit Christmas in Year 1; Diwali, which gets a September buy, never runs out."),
        html.Div(className="grid", children=[
            tj(f1, "Product:y", "tj-so-bar", xf, height=420),
            tj(f2, "Product:y|Season:c0", "tj-so-season", xf, height=420),
            tj(f3, "Month:x", "tj-so-month", xf, legend=False),
            tj(f4, "Store:y", "tj-so-store", xf, legend=False),
            table,
        ]),
    ]
