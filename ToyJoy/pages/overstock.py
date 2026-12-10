import dash
from dash import html, callback, Output, dash_table
import plotly.express as px
from ToyJoy.shell import FILTERS
from ToyJoy.data import by_product, EXCESS, POST, STATUS
from ToyJoy.helpers import tj, data, CAT_COLORS, STATUS_COLORS
from common.ui import chart, page_header, insight, empty_figure, inr, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/toyjoy/overstock", name="Excess inventory", order=1, icon="▣")

layout = html.Div([
    page_header("Excess inventory", "Which products tie up capital: stock far above the demand that follows."),
    html.Div(id="tj-os-body"),
])


@callback(Output("tj-os-body", "children"), *FILTERS)
def update(start, end, cats, stores, xf):
    base, d, D = data(start, end, cats, stores, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    names = set(d["ProductName"])
    po = POST[POST["ProductName"].isin(names)].sort_values("Excess value", ascending=False)
    ex = EXCESS[EXCESS["ProductName"].isin(names)].sort_values("Excess value", ascending=False)
    cards = html.Div(className="kpi-row", children=[
        kpi("Excess after holidays (Jan 2026)", inr(po["Excess value"].sum()), f"of {inr(po['Stock value'].sum())} stock", "bad"),
        kpi("Products with 20+ weeks of cover", f"{int((po['Cover (weeks)'] > 20).sum())}", "end of Jan 2026", "bad"),
        kpi("Excess now (Nov 2026)", inr(ex["Excess value"].sum()), "vs Dec–Feb forecast", "bad" if ex["Excess value"].sum() else "good"),
        kpi("Stock value now", inr((ex["Stock now"] * ex["Unit cost"]).sum()), "before the Christmas season"),
    ])
    top = po[po["Excess value"] > 0].head(12).sort_values("Excess value")
    f1 = px.bar(top, x="Excess value", y="ProductName", orientation="h", color="Category", color_discrete_map=CAT_COLORS, text_auto=".3s",
                title="Excess stock value after the 2025 holiday season (end of Jan 2026)")
    f1.update_xaxes(title=None, tickprefix="₹"); f1.update_yaxes(title=None, categoryorder="total ascending")
    p = by_product(D("Product", "Status"))
    p["Status"] = p["ProductName"].map(STATUS)
    f2 = px.scatter(p, x="Turnover", y="Weeks of cover", size="AvgStockValue", color="Status", color_discrete_map=STATUS_COLORS,
                    hover_name="ProductName", custom_data=["ProductName"], size_max=36, text=p["ProductName"].where(p["Weeks of cover"].rank(ascending=False) <= 3, ""),
                    title="Turnover vs weeks of cover (bubble = average stock value)")
    f2.update_traces(textposition="top center", textfont_size=9)
    f2.update_xaxes(title="Turnover (× per year)"); f2.update_yaxes(title="Weeks of cover")
    st = D("Month").groupby(["Month", "Date", "Category"])["StockValue"].sum().groupby(["Month", "Category"]).mean().reset_index()
    f3 = px.area(st, x="Month", y="StockValue", color="Category", color_discrete_map=CAT_COLORS, title="Average inventory value by category")
    f3.update_yaxes(title=None, tickprefix="₹"); f3.update_xaxes(title=None)
    t = po[po["Excess value"] > 0][["ProductName", "Category", "Stock", "Next 13 wks demand", "Cover (weeks)", "Excess units", "Excess value"]].copy()
    t["Excess value"] = t["Excess value"].map(inr); t["Cover (weeks)"] = t["Cover (weeks)"].map(lambda v: f"{v:.0f}")
    t["Next 13 wks demand"] = t["Next 13 wks demand"].round().astype(int); t["Stock"] = t["Stock"].astype(int); t["Excess units"] = t["Excess units"].astype(int)
    table = html.Div(className="card full", children=[
        html.H3("Overstocked products after the holiday season"),
        dash_table.DataTable(t.to_dict("records"), [{"name": c, "id": c} for c in t.columns], page_size=10,
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
        html.P("Excess = stock at the end of Jan 2026 above 1.25 × the demand of the next 13 weeks. Filters on category and store "
               "narrow the product list; values are for all stores.", className="muted"),
    ]) if len(t) else html.Div()
    lead = po.iloc[0] if len(po) else None
    msg = (f"{lead['ProductName']} ended the holidays with {lead['Cover (weeks)']:.0f} weeks of stock ({inr(lead['Excess value'])} excess). "
           "The excess comes from two sources: fading fads (Turbo Spinner Tops, Glitter Unicorn) bought on last year's sales, and "
           "premium items over-bought for the 2025 holidays (Princess Castle, Robo Warrior, Chess Deluxe, Solar System jigsaw).") if lead is not None else ""
    return [
        cards, insight(msg),
        html.Div(className="grid", children=[
            tj(f1, "Product:y", "tj-os-bar", xf, height=420),
            tj(f2, "Product:c0", "tj-os-scatter", xf, height=420),
            tj(f3, "Month:x", "tj-os-area", xf, "full", 320),
            table,
        ]),
    ]
