import dash
from dash import html, callback, Input, Output, dash_table
import plotly.express as px
from data import filtered, avg_daily_sales
from components import style, chart, page_header, insight, inr, empty_figure

dash.register_page(__name__, path="/stores", name="Store performance", order=4, icon="▦")

layout = html.Div([
    page_header("Store performance", "Which stores are underperforming, and the signals that explain why."),
    html.Div(id="st-body"),
])


@callback(Output("st-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"))
def update(start, end, stores, cats):
    d = filtered(start, end, None, cats)  # store chart always compares all stores
    if d.empty:
        return chart(empty_figure(), "full")
    s = d.groupby("StoreID").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                 Invoices=("InvoiceNo", "nunique"), Discount=("Discount", "mean")).reset_index()
    s["Margin %"] = 100 * s["Profit"] / s["Revenue"]; s["AOV"] = s["Revenue"] / s["Invoices"]
    cash = d.drop_duplicates("InvoiceNo").groupby("StoreID")["PaymentMode"].apply(lambda x: 100 * (x == "Cash").mean())
    s["Cash %"] = s["StoreID"].map(cash)
    cut = s["Revenue"].quantile(0.10)
    s["Status"] = s["Revenue"].le(cut).map({True: "Bottom 10%", False: "Other stores"})
    if stores:
        s.loc[s["StoreID"].isin(stores), "Status"] = "Selected"
    s = s.sort_values("Revenue", ascending=False)
    colors = {"Bottom 10%": "#E0607E", "Other stores": "#B9A6EE", "Selected": "#E0A82E"}
    f1 = px.bar(s, x="StoreID", y="Revenue", color="Status", color_discrete_map=colors, title="Sales by store")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None, tickangle=-60)
    f2 = px.scatter(s, x="Discount", y="Margin %", size="Revenue", color="Status", hover_name="StoreID",
                    color_discrete_map=colors, title="Avg discount vs margin by store (bubble = sales)")
    f2.update_xaxes(title="Avg discount", ticksuffix="%"); f2.update_yaxes(title="Margin", ticksuffix="%")
    f3 = px.scatter(s, x="Invoices", y="AOV", color="Status", hover_name="StoreID", color_discrete_map=colors,
                    title="Footfall (transactions) vs average order value")
    f3.update_yaxes(title="AOV", tickprefix="₹"); f3.update_xaxes(title="Transactions")
    low = s.sort_values("Revenue").head(5)[["StoreID", "Revenue", "Invoices", "AOV", "Discount", "Margin %", "Cash %"]].copy()
    avg = s[["Invoices", "AOV", "Discount", "Margin %", "Cash %"]].mean()
    for col, f in [("Revenue", inr), ("AOV", inr)]:
        low[col] = low[col].map(f)
    for col in ["Discount", "Margin %", "Cash %"]:
        low[col] = low[col].map(lambda v: f"{v:.1f}%")
    table = html.Div(className="card half", children=[
        html.H3("Bottom 5 stores"),
        dash_table.DataTable(low.to_dict("records"), [{"name": i, "id": i} for i in low.columns],
                             style_cell={"fontFamily": "Inter, Segoe UI, Arial", "fontSize": 13, "padding": "6px"},
                             style_header={"backgroundColor": "#EFE9FC", "fontWeight": "600"}),
        html.P(f"Chain average: {avg['Invoices']:,.0f} transactions · {avg['Discount']:.1f}% discount · "
               f"{avg['Margin %']:.1f}% margin · {avg['Cash %']:.0f}% cash", className="muted"),
    ])
    names = ", ".join(s.sort_values("Revenue").head(5)["StoreID"])
    return [
        insight(f"The weakest stores ({names}) have far fewer transactions than the chain average and the deepest "
                "discounts. That points to a footfall problem, not a basket-size problem, which discounting isn't fixing."),
        html.Div(className="grid", children=[chart(style(f1, 380), "full"), chart(style(f2)), chart(style(f3)), table]),
    ]
