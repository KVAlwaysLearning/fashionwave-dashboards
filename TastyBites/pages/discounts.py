import dash
from dash import html, callback, Output
import plotly.express as px
from TastyBites.shell import FILTERS
from TastyBites.data import kpis, POLICY_MAX_DISCOUNT
from TastyBites.helpers import tb, data, CAT_COLORS, order_bands
from common.ui import chart, page_header, insight, empty_figure, inr, kpi

dash.register_page(__name__, path="/tastybites/discounts", name="Discount impact", order=3, icon="%")

layout = html.Div([
    page_header("Discount impact", "How discounts and promotions change profit margin, by product and category."),
    html.Div(id="tb-dc-body"),
])


@callback(Output("tb-dc-body", "children"), *FILTERS)
def update(start, end, cats, prods, xf):
    base, d, D = data(start, end, cats, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    k = kpis(d)
    br = d[d["PolicyBreach"]]
    cards = html.Div(className="kpi-row", children=[
        kpi("Profit lost to discounts", inr(k["discount_given"]), f"{100*k['discount_given']/k['profit']:.0f}% of current profit", "bad"),
        kpi("Discounted share of revenue", f"{k['discounted_share']:.0f}%"),
        kpi("Margin before discounts", f"{k['margin_before_discount']:.1f}%", f"after: {k['margin']:.1f}%"),
        kpi(f"Breaches (>{POLICY_MAX_DISCOUNT}%)", f"{len(br):,}", f"margin {100*br['Profit'].sum()/br['Revenue'].sum():.1f}%" if len(br) else "", "bad" if len(br) else "good"),
    ])
    b = order_bands(D("DiscountBand").groupby("DiscountBand").agg(R=("Revenue", "sum"), P=("Profit", "sum"),
                                                                    L=("Revenue", "size"), U=("Quantity", "sum")).reset_index())
    b["Margin %"] = 100 * b["P"] / b["R"]; b["Units per line"] = b["U"] / b["L"]
    f1 = px.bar(b, x="DiscountBand", y="Margin %", text_auto=".1f", title="Profit margin by discount level")
    f1.update_traces(marker_color="#39FF14"); f1.update_yaxes(title=None, ticksuffix="%"); f1.update_xaxes(title=None)
    cb = order_bands(D("DiscountBand", "Category").groupby(["Category", "DiscountBand"]).agg(R=("Revenue", "sum"), P=("Profit", "sum")).reset_index())
    cb["Margin %"] = 100 * cb["P"] / cb["R"]
    f2 = px.line(cb, x="DiscountBand", y="Margin %", color="Category", markers=True, custom_data=["Category"],
                 color_discrete_map=CAT_COLORS, title="Margin by discount level and category")
    f2.add_hline(y=0, line_dash="dot", line_color="#FF4F6D"); f2.update_yaxes(title=None, ticksuffix="%"); f2.update_xaxes(title=None)
    lost = D("ProductName").groupby(["ProductName", "Category"]).DiscountGiven.sum().reset_index().sort_values("DiscountGiven").tail(12)
    f3 = px.bar(lost, x="DiscountGiven", y="ProductName", orientation="h", color="Category", color_discrete_map=CAT_COLORS,
                text_auto=".3s", title="Profit lost to discounts by product (top 12)")
    f3.update_xaxes(title=None, tickprefix="₹"); f3.update_yaxes(title=None)
    mt = D("Month").groupby(["Month", "Category"]).agg(Disc=("Discount", "mean")).reset_index()
    f4 = px.line(mt, x="Month", y="Disc", color="Category", color_discrete_map=CAT_COLORS, custom_data=["Category"],
                 title="Average discount by month and category")
    f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    cu = D("CustomerType").groupby("CustomerType").agg(Disc=("Discount", "mean"), R=("Revenue", "sum"), P=("Profit", "sum")).reset_index()
    cu["Margin %"] = 100 * cu["P"] / cu["R"]
    f5 = px.bar(cu, x="CustomerType", y="Disc", text_auto=".1f", title="Average discount by customer type")
    f5.update_traces(marker_color="#00FFA3"); f5.update_yaxes(title=None, ticksuffix="%"); f5.update_xaxes(title=None)
    bb = b.set_index("DiscountBand")["Margin %"]
    return [
        cards,
        insight(f"Margin falls from {bb.iloc[0]:.0f}% at full price to {bb.iloc[-1]:.0f}% on the deepest discounts. Meals and fries "
                "turn loss-making above 20%. Most discount money goes on items that are already thin-margin."),
        html.Div(className="grid", children=[
            tb(f1, "DiscountBand:x", "tb-dc-band", xf, legend=False),
            tb(f2, "DiscountBand:x|Category:c0", "tb-dc-cat", xf),
            tb(f3, "ProductName:y", "tb-dc-lost", xf, height=420),
            tb(f4, "Month:x|Category:c0", "tb-dc-month", xf, height=420),
            tb(f5, "CustomerType:x", "tb-dc-cust", xf, legend=False),
        ]),
    ]
