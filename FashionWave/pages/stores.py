import dash
from dash import html, callback, Input, Output, dash_table
import plotly.express as px
from FashionWave.data import filtered, apply_xf
from FashionWave.components import (TABLE_CELL, TABLE_HEADER, TABLE_HOVER, chart, xchart, page_header, insight, inr, empty_figure)

dash.register_page(__name__, path="/fashionwave/stores", name="Store performance", order=4, icon="▦")

layout = html.Div([
    page_header("Store performance", "Which stores are underperforming, and the signals that explain why."),
    html.Div(id="st-body"),
])

COLORS = {"Bottom 10%": "#FF4F6D", "Other stores": "#1E9E45", "Selected": "#F5E50A"}


@callback(Output("st-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"), Input("xf", "data"))
def update(start, end, stores, cats, xf):
    base = filtered(start, end, None, cats)  # store charts always compare all stores
    d = apply_xf(base, xf, exclude=("StoreID",))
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
    f1 = px.bar(s, x="StoreID", y="Revenue", color="Status", color_discrete_map=COLORS, title="Sales by store")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None, tickangle=-60)
    f2 = px.scatter(s, x="Discount", y="Margin %", size="Revenue", color="Status", hover_name="StoreID",
                    custom_data=["StoreID"], color_discrete_map=COLORS, title="Avg discount vs margin by store (bubble = sales)")
    f2.update_xaxes(title="Avg discount", ticksuffix="%"); f2.update_yaxes(title="Margin", ticksuffix="%")
    f3 = px.scatter(s, x="Invoices", y="AOV", color="Status", hover_name="StoreID", custom_data=["StoreID"],
                    color_discrete_map=COLORS, title="Footfall (transactions) vs average order value")
    f3.update_yaxes(title="AOV", tickprefix="₹"); f3.update_xaxes(title="Transactions")
    low = s.sort_values("Revenue").head(5)[["StoreID", "Revenue", "Invoices", "AOV", "Discount", "Margin %", "Cash %"]].copy()
    avg = s[["Invoices", "AOV", "Discount", "Margin %", "Cash %"]].mean()
    for col in ["Revenue", "AOV"]:
        low[col] = low[col].map(inr)
    for col in ["Discount", "Margin %", "Cash %"]:
        low[col] = low[col].map(lambda v: f"{v:.1f}%")
    table = html.Div(className="card half", children=[
        html.H3("Bottom 5 stores"),
        dash_table.DataTable(low.to_dict("records"), [{"name": i, "id": i} for i in low.columns],
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
        html.P(f"Chain average: {avg['Invoices']:,.0f} transactions · {avg['Discount']:.1f}% discount · "
               f"{avg['Margin %']:.1f}% margin · {avg['Cash %']:.0f}% cash", className="muted"),
    ])
    names = ", ".join(s.sort_values("Revenue").head(5)["StoreID"])
    return [
        insight(f"The weakest stores ({names}) have far fewer transactions than the chain average and the deepest "
                "discounts. That points to a footfall problem, not a basket-size problem, which discounting isn't fixing."),
        html.Div(className="grid", children=[
            xchart(f1, "StoreID:x", "st-bar", xf, "full", 380),
            xchart(f2, "StoreID:c0", "st-disc", xf), xchart(f3, "StoreID:c0", "st-foot", xf), table,
        ]),
    ]
