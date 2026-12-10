import dash
from dash import html, callback, Input, Output
import plotly.express as px
from FashionWave.data import filtered, apply_xf
from FashionWave.components import chart, xchart, page_header, insight, kpi, inr, empty_figure

dash.register_page(__name__, path="/fashionwave/customers", name="Customer segments", order=5, icon="◍")

layout = html.Div([
    page_header("Customer segments", "How new and returning customers buy, and segments to target."),
    html.Div(id="cu-body"),
])


def invoices(d):
    return d.groupby("InvoiceNo").agg(CustomerType=("CustomerType", "first"), Segment=("Segment", "first"),
                                      Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                      Discount=("Discount", "mean"), Items=("Quantity", "sum"),
                                      DayType=("DayType", "first"), PaymentMode=("PaymentMode", "first")).reset_index()


@callback(Output("cu-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"), Input("xf", "data"))
def update(start, end, stores, cats, xf):
    base = filtered(start, end, stores, cats)
    d = apply_xf(base, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    D = lambda *dims: apply_xf(base, xf, exclude=dims)
    inv = invoices(d)
    ct_all = inv.groupby("CustomerType").agg(AOV=("Revenue", "mean"), Revenue=("Revenue", "sum"))
    val = lambda t, c, f: f(ct_all.loc[t, c]) if t in ct_all.index else "–"
    cards = html.Div(className="kpi-row", children=[
        kpi("AOV: returning", val("Returning", "AOV", inr)),
        kpi("AOV: new", val("New", "AOV", inr)),
        kpi("Returning share of sales", val("Returning", "Revenue", lambda v: f"{100*v/inv['Revenue'].sum():.0f}%")),
        kpi("Items per basket", f"{inv['Items'].mean():.2f}", "all customers"),
    ])
    ct = invoices(D("CustomerType")).groupby("CustomerType").agg(AOV=("Revenue", "mean")).reset_index()
    f1 = px.bar(ct, x="CustomerType", y="AOV", color="CustomerType", text_auto=".4s", title="Average order value by customer type")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    sg = invoices(D("Segment")).groupby("Segment").agg(Invoices=("InvoiceNo", "size"), Revenue=("Revenue", "sum"),
                                                     Profit=("Profit", "sum"), AOV=("Revenue", "mean")).reset_index()
    sg["Margin %"] = 100 * sg["Profit"] / sg["Revenue"]
    f2 = px.scatter(sg, x="AOV", y="Margin %", size="Revenue", color="Segment", text="Segment", custom_data=["Segment"],
                    title="Customer segments: spend vs margin (bubble = sales)")
    f2.update_traces(textposition="top center")
    if len(sg):
        f2.update_xaxes(title="AOV", tickprefix="₹", range=[sg["AOV"].min() * 0.8, sg["AOV"].max() * 1.2])
    f2.update_yaxes(title="Margin", ticksuffix="%")
    pm = invoices(D("CustomerType", "PaymentMode")).groupby(["CustomerType", "PaymentMode"]).size().reset_index(name="n")
    pm["Share %"] = 100 * pm["n"] / pm.groupby("CustomerType")["n"].transform("sum")
    f3 = px.bar(pm, x="CustomerType", y="Share %", color="PaymentMode", barmode="stack", text_auto=".0f",
                custom_data=["PaymentMode"], title="Payment mode by customer type")
    f3.update_yaxes(title=None, ticksuffix="%"); f3.update_xaxes(title=None)
    dm = invoices(D("DayType", "Segment")).groupby(["DayType", "Segment"]).size().reset_index(name="n")
    dm["Share %"] = 100 * dm["n"] / dm.groupby("DayType")["n"].transform("sum")
    f4 = px.bar(dm, x="DayType", y="Share %", color="Segment", barmode="stack", text_auto=".0f",
                custom_data=["Segment"], title="Segment mix: weekday vs weekend")
    f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    return [
        cards,
        insight("Returning customers spend more per order and need less discounting. Weekends attract more new and "
                "deal-seeking shoppers, so weekend offers should aim to turn them into loyal regulars, not cut prices across the board."),
        html.Div(className="grid", children=[
            xchart(f1, "CustomerType:x", "cu-aov", xf, legend=False),
            xchart(f2, "Segment:c0", "cu-seg", xf, height=380, legend=False),
            xchart(f3, "CustomerType:x|PaymentMode:c0", "cu-pay", xf),
            xchart(f4, "DayType:x|Segment:c0", "cu-mix", xf),
        ]),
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
