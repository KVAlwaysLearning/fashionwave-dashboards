import dash
from dash import html, callback, Output, dash_table
import plotly.express as px
from TastyBites.shell import FILTERS
from TastyBites.data import by_product
from TastyBites.helpers import tb, data, CAT_COLORS, QUAD_COLORS
from common.ui import chart, page_header, insight, empty_figure, inr, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/tastybites/products", name="Product profitability", order=1, icon="▤")

layout = html.Div([
    page_header("Product profitability", "Which products and categories generate the most revenue and profit."),
    html.Div(id="tb-pr-body"),
])


@callback(Output("tb-pr-body", "children"), *FILTERS)
def update(start, end, cats, prods, xf):
    base, d, D = data(start, end, cats, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    p = by_product(D("ProductName", "Quadrant"))
    top = p.sort_values("Profit").tail(15)
    f1 = px.bar(top, x="Profit", y="ProductName", orientation="h", color="Category", color_discrete_map=CAT_COLORS,
                text_auto=".3s", title="Top products by profit")
    f1.update_xaxes(title=None, tickprefix="₹"); f1.update_yaxes(title=None)
    f2 = px.scatter(p, x="Units", y="Margin %", size="Profit", color="Quadrant", hover_name="ProductName",
                    custom_data=["ProductName"], color_discrete_map=QUAD_COLORS, size_max=40,
                    title="Product matrix: units sold vs margin (bubble = profit)")
    f2.add_hline(y=100 * p["Profit"].sum() / p["Revenue"].sum(), line_dash="dot", line_color="#7FA889")
    f2.add_vline(x=p["Units"].median(), line_dash="dot", line_color="#7FA889")
    f2.update_xaxes(title="Units sold"); f2.update_yaxes(title="Margin", ticksuffix="%")
    pr = p.sort_values("Profit", ascending=False).copy()
    pr["Cumulative profit %"] = pr["Profit"].cumsum() / pr["Profit"].sum() * 100
    f3 = px.bar(pr, x="ProductName", y="Profit share %", title="Contribution to total profit (Pareto)")
    f3.update_traces(marker_color="#39FF14")
    f3.add_scatter(x=pr["ProductName"], y=pr["Cumulative profit %"], mode="lines+markers", name="Cumulative %",
                   line=dict(color="#F5E50A"))
    f3.update_yaxes(title=None, ticksuffix="%"); f3.update_xaxes(title=None, tickangle=-60, tickfont=dict(size=10))
    n80 = int((pr["Cumulative profit %"] < 80).sum()) + 1
    rev = p.sort_values("Revenue").tail(15)
    f4 = px.bar(rev, x="Revenue", y="ProductName", orientation="h", color="Category", color_discrete_map=CAT_COLORS,
                text_auto=".3s", title="Top products by revenue")
    f4.update_xaxes(title=None, tickprefix="₹"); f4.update_yaxes(title=None)
    low = p.sort_values("Margin %").head(8)[["ProductName", "Category", "Revenue", "Profit", "Margin %", "Units"]].copy()
    low["Revenue"] = low["Revenue"].map(inr); low["Profit"] = low["Profit"].map(inr)
    low["Margin %"] = low["Margin %"].map(lambda v: f"{v:.1f}%"); low["Units"] = low["Units"].map(lambda v: f"{int(v):,}")
    table = html.Div(className="card half", children=[
        html.H3("Lowest-margin products"),
        dash_table.DataTable(low.to_dict("records"), [{"name": c, "id": c} for c in low.columns],
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
        html.P("Quadrants: Stars = high units, high margin · Volume traps = high units, low margin · "
               "Hidden gems = low units, high margin · Underperformers = low units, low margin. "
               "Lines show the median units and the overall margin.", className="muted"),
    ])
    best = p.loc[p["Profit"].idxmax()]; topr = p.loc[p["Revenue"].idxmax()]
    return [
        insight(f"{best['ProductName']} is the most profitable item ({inr(best['Profit'])}), while {topr['ProductName']} brings in the "
                f"most revenue ({inr(topr['Revenue'])}) at only {topr['Margin %']:.0f}% margin. {n80} of {len(p)} products earn 80% of all profit."),
        html.Div(className="grid", children=[
            tb(f1, "ProductName:y", "tb-pr-profit", xf, height=440),
            tb(f4, "ProductName:y", "tb-pr-rev", xf, height=440),
            tb(f2, "ProductName:c0", "tb-pr-matrix", xf, "full", 440),
            tb(f3, "ProductName:x", "tb-pr-pareto", xf, height=400),
            table,
        ]),
    ]
