import dash
from dash import html, callback, Input, Output, dash_table
import plotly.express as px
from FashionWave.data import filtered, apply_xf
from FashionWave.components import (TABLE_CELL, TABLE_HEADER, TABLE_HOVER, chart, xchart, page_header, insight,
                        CATEGORY_COLORS, empty_figure, inr)

dash.register_page(__name__, path="/fashionwave/categories", name="Categories & products", order=1, icon="▤")

layout = html.Div([
    page_header("Categories and products", "Which categories and products drive revenue and profit, and which drag it down."),
    html.Div(id="cat-body"),
])


def by_cat(d):
    c = d.groupby("Category").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                  Units=("Quantity", "sum")).reset_index()
    c["Margin %"] = 100 * c["Profit"] / c["Revenue"]
    return c


@callback(Output("cat-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"), Input("xf", "data"))
def update(start, end, stores, cats, xf):
    base = filtered(start, end, stores, cats)
    d = apply_xf(base, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    D = lambda *dims: apply_xf(base, xf, exclude=dims)
    c = by_cat(D("Category"))
    long = c.melt(id_vars="Category", value_vars=["Revenue", "Profit"], var_name="Measure")
    f1 = px.bar(long, x="Category", y="value", color="Measure", barmode="group",
                title="Revenue and profit by category", text_auto=".3s")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    f2 = px.bar(c.sort_values("Margin %"), x="Category", y="Margin %", color="Category",
                color_discrete_map=CATEGORY_COLORS, title="Profit margin by category", text_auto=".1f")
    f2.update_yaxes(title=None, ticksuffix="%"); f2.update_xaxes(title=None)
    f3 = px.bar(c, x="Category", y="Units", color="Category", color_discrete_map=CATEGORY_COLORS,
                title="Units sold by category", text_auto=",")
    f3.update_yaxes(title=None); f3.update_xaxes(title=None)

    p = D("ProductID").groupby(["ProductID", "Category"]).agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                                             Units=("Quantity", "sum")).reset_index()
    p["Margin %"] = 100 * p["Profit"] / p["Revenue"]
    f4 = px.scatter(p, x="Revenue", y="Margin %", size="Units", color="Category", hover_name="ProductID",
                    custom_data=["ProductID"], color_discrete_map=CATEGORY_COLORS,
                    title="Products: revenue vs margin (bubble = units) · click a bubble to filter")
    f4.update_xaxes(title="Revenue", tickprefix="₹"); f4.update_yaxes(title="Margin", ticksuffix="%")
    pf = d.groupby(["ProductID", "Category"]).agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                                  Units=("Quantity", "sum")).reset_index()
    pf["Margin %"] = 100 * pf["Profit"] / pf["Revenue"]
    weak = pf.sort_values("Margin %").head(8).copy()
    weak["Revenue"] = weak["Revenue"].map(inr); weak["Profit"] = weak["Profit"].map(inr)
    weak["Margin %"] = weak["Margin %"].map(lambda v: f"{v:.1f}%")
    table = html.Div(className="card half", children=[
        html.H3("Lowest-margin products"),
        dash_table.DataTable(weak.to_dict("records"), [{"name": i, "id": i} for i in weak.columns],
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
    ])
    cc = by_cat(d)
    top = cc.loc[cc["Revenue"].idxmax()]; best = cc.loc[cc["Margin %"].idxmax()]; worst = cc.loc[cc["Margin %"].idxmin()]
    return [
        insight(f"{top['Category']} earns the most revenue ({inr(top['Revenue'])}), {best['Category']} has the best "
                f"margin ({best['Margin %']:.1f}%) and {worst['Category']} the thinnest ({worst['Margin %']:.1f}%)."),
        html.Div(className="grid", children=[
            xchart(f1, "Category:x", "cat-rev", xf), xchart(f2, "Category:x", "cat-margin", xf, legend=False),
            xchart(f3, "Category:x", "cat-units", xf, legend=False), table,
            xchart(f4, "ProductID:c0", "cat-prod", xf, "full", 420),
        ]),
    ]
