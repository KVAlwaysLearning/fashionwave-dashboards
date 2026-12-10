import dash
from dash import html, callback, Input, Output, dash_table
import plotly.express as px
from data import filtered, margin
from components import style, chart, page_header, insight, CATEGORY_COLORS, empty_figure, inr

dash.register_page(__name__, path="/categories", name="Categories & products", order=1, icon="▤")

layout = html.Div([
    page_header("Categories and products", "Which categories and products drive revenue and profit, and which drag it down."),
    html.Div(id="cat-body"),
])


@callback(Output("cat-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"))
def update(start, end, stores, cats):
    d = filtered(start, end, stores, cats)
    if d.empty:
        return chart(empty_figure(), "full")
    c = d.groupby("Category").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                  Units=("Quantity", "sum")).reset_index()
    c["Margin %"] = 100 * c["Profit"] / c["Revenue"]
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

    p = d.groupby(["ProductID", "Category"]).agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                                 Units=("Quantity", "sum")).reset_index()
    p["Margin %"] = 100 * p["Profit"] / p["Revenue"]
    f4 = px.scatter(p, x="Revenue", y="Margin %", size="Units", color="Category", hover_name="ProductID",
                    color_discrete_map=CATEGORY_COLORS, title="Products: revenue vs margin (bubble = units)")
    f4.update_xaxes(title="Revenue", tickprefix="₹"); f4.update_yaxes(title="Margin", ticksuffix="%")
    weak = p.sort_values("Margin %").head(8).copy()
    weak["Revenue"] = weak["Revenue"].map(inr); weak["Profit"] = weak["Profit"].map(inr)
    weak["Margin %"] = weak["Margin %"].map(lambda v: f"{v:.1f}%")
    table = html.Div(className="card half", children=[
        html.H3("Lowest-margin products"),
        dash_table.DataTable(weak.to_dict("records"), [{"name": i, "id": i} for i in weak.columns],
                             style_cell={"fontFamily": "Inter, Segoe UI, Arial", "fontSize": 13, "padding": "6px"},
                             style_header={"backgroundColor": "#EFE9FC", "fontWeight": "600"}),
    ])
    top = c.loc[c["Revenue"].idxmax()]; best = c.loc[c["Margin %"].idxmax()]; worst = c.loc[c["Margin %"].idxmin()]
    return [
        insight(f"{top['Category']} earns the most revenue ({inr(top['Revenue'])}), but {best['Category']} has the best "
                f"margin ({best['Margin %']:.1f}%). {worst['Category']} has the thinnest margin ({worst['Margin %']:.1f}%)."),
        html.Div(className="grid", children=[
            chart(style(f1)), chart(style(f2, legend=False)),
            chart(style(f3, legend=False)), table,
            chart(style(f4, 420), "full"),
        ]),
    ]
