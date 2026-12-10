import dash
from dash import html, callback, Input, Output
import plotly.express as px
from data import filtered
from components import style, chart, page_header, insight, kpi, inr, empty_figure

dash.register_page(__name__, path="/customers", name="Customer segments", order=5, icon="◍")

layout = html.Div([
    page_header("Customer segments", "How new and returning customers buy, and segments to target."),
    html.Div(id="cu-body"),
])


def segment(row):
    if row["CustomerType"] == "Returning" and row["Revenue"] >= row["aov_cut"]:
        return "Loyal high-value"
    if row["CustomerType"] == "Returning":
        return "Loyal regular"
    if row["Discount"] >= 20:
        return "Deal seekers"
    if row["CustomerType"] == "New":
        return "New full-price"
    return "Unknown"


@callback(Output("cu-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"))
def update(start, end, stores, cats):
    d = filtered(start, end, stores, cats)
    if d.empty:
        return chart(empty_figure(), "full")
    inv = d.groupby("InvoiceNo").agg(CustomerType=("CustomerType", "first"), Revenue=("Revenue", "sum"),
                                     Profit=("Profit", "sum"), Discount=("Discount", "mean"),
                                     Items=("Quantity", "sum"), DayType=("DayType", "first"),
                                     PaymentMode=("PaymentMode", "first")).reset_index()
    inv["aov_cut"] = inv["Revenue"].quantile(0.75)
    inv["Segment"] = inv.apply(segment, axis=1)
    ct = inv.groupby("CustomerType").agg(AOV=("Revenue", "mean"), Items=("Items", "mean"),
                                         Discount=("Discount", "mean"), Revenue=("Revenue", "sum"),
                                         Profit=("Profit", "sum")).reset_index()
    ct["Margin %"] = 100 * ct["Profit"] / ct["Revenue"]
    r = ct.set_index("CustomerType")
    cards = html.Div(className="kpi-row", children=[
        kpi("AOV: returning", inr(r.loc["Returning", "AOV"]) if "Returning" in r.index else "–"),
        kpi("AOV: new", inr(r.loc["New", "AOV"]) if "New" in r.index else "–"),
        kpi("Returning share of sales", f"{100*r.loc['Returning','Revenue']/ct['Revenue'].sum():.0f}%" if "Returning" in r.index else "–"),
        kpi("Items per basket", f"{inv['Items'].mean():.2f}", "all customers"),
    ])
    f1 = px.bar(ct, x="CustomerType", y="AOV", color="CustomerType", text_auto=".4s", title="Average order value by customer type")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    sg = inv.groupby("Segment").agg(Invoices=("InvoiceNo", "size"), Revenue=("Revenue", "sum"),
                                    Profit=("Profit", "sum"), AOV=("Revenue", "mean")).reset_index()
    sg["Margin %"] = 100 * sg["Profit"] / sg["Revenue"]
    f2 = px.scatter(sg, x="AOV", y="Margin %", size="Revenue", color="Segment", text="Segment",
                    title="Customer segments: spend vs margin (bubble = sales)")
    f2.update_traces(textposition="top center")
    f2.update_xaxes(title="AOV", tickprefix="₹", range=[sg["AOV"].min() * 0.85, sg["AOV"].max() * 1.15])
    f2.update_yaxes(title="Margin", ticksuffix="%")
    pm = inv.groupby(["CustomerType", "PaymentMode"]).size().reset_index(name="n")
    pm["Share %"] = 100 * pm["n"] / pm.groupby("CustomerType")["n"].transform("sum")
    f3 = px.bar(pm, x="CustomerType", y="Share %", color="PaymentMode", barmode="stack", text_auto=".0f",
                title="Payment mode by customer type")
    f3.update_yaxes(title=None, ticksuffix="%"); f3.update_xaxes(title=None)
    dm = inv.groupby(["DayType", "Segment"]).size().reset_index(name="n")
    dm["Share %"] = 100 * dm["n"] / dm.groupby("DayType")["n"].transform("sum")
    f4 = px.bar(dm, x="DayType", y="Share %", color="Segment", barmode="stack", text_auto=".0f",
                title="Segment mix: weekday vs weekend")
    f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    return [
        cards,
        insight("Returning customers spend more per order and need less discounting. Weekends attract more "
                "new and deal-seeking shoppers, so weekend offers should aim to turn them into loyal regulars "
                "rather than cut prices across the board."),
        html.Div(className="grid", children=[chart(style(f1, legend=False)), chart(style(f2, 380, legend=False)),
                                             chart(style(f3)), chart(style(f4))]),
        html.Div(className="card full", children=[
            html.H3("Segment definitions"),
            html.Ul([
                html.Li("Loyal high-value: returning customer, order in the top 25% by value"),
                html.Li("Loyal regular: returning customer, other orders"),
                html.Li("Deal seekers: new customer buying at 20%+ average discount"),
                html.Li("New full-price: new customer buying at under 20% discount"),
                html.Li("Unknown: customer type missing in the data"),
            ]),
        ]),
    ]
