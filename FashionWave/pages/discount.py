import dash
from dash import html, callback, Input, Output
import plotly.express as px
from FashionWave.data import filtered, kpis, POLICY_MAX_DISCOUNT, apply_xf
from FashionWave.components import chart, xchart, page_header, insight, kpi, inr, CATEGORY_COLORS, empty_figure

dash.register_page(__name__, path="/fashionwave/discounts", name="Discount impact", order=3, icon="%")

layout = html.Div([
    page_header("Discount impact", "How discounts change sales volume and profit margin, including policy breaches above 30%."),
    html.Div(id="dc-body"),
])


def bands(d):
    b = d.groupby("DiscountBand", observed=True).agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                                     Lines=("Revenue", "size"), Units=("Quantity", "sum")).reset_index()
    b["Margin %"] = 100 * b["Profit"] / b["Revenue"]; b["Units per line"] = b["Units"] / b["Lines"]
    b["DiscountBand"] = b["DiscountBand"].astype(str)
    return b


@callback(Output("dc-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"), Input("xf", "data"))
def update(start, end, stores, cats, xf):
    base = filtered(start, end, stores, cats)
    d = apply_xf(base, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    D = lambda *dims: apply_xf(base, xf, exclude=dims)
    k = kpis(d)
    breach = d[d["PolicyBreach"]]
    cards = html.Div(className="kpi-row", children=[
        kpi("Discount impact on margin", f"−{k['discount_impact']:.1f} pts", "discounted vs full-price sales", "bad"),
        kpi("Discounted share of sales", f"{100*d.loc[d['Discount']>0,'Revenue'].sum()/d['Revenue'].sum():.0f}%"),
        kpi("Discount given away", inr((d['GrossSales']-d['Revenue']).sum()), "gross minus net sales"),
        kpi(f"Policy breaches (>{POLICY_MAX_DISCOUNT}%)", f"{len(breach):,} lines",
            f"{breach['Revenue'].sum()/d['Revenue'].sum()*100:.1f}% of sales", "bad" if len(breach) else "good"),
    ])
    b = bands(D("DiscountBand"))
    f1 = px.bar(b, x="DiscountBand", y="Margin %", text_auto=".1f", title="Profit margin by discount level")
    f1.update_traces(marker_color="#39FF14"); f1.update_yaxes(title=None, ticksuffix="%"); f1.update_xaxes(title=None)
    f2 = px.bar(b, x="DiscountBand", y="Units per line", text_auto=".2f",
                title="Units per order line by discount level (volume uplift)")
    f2.update_traces(marker_color="#00FFA3"); f2.update_yaxes(title=None); f2.update_xaxes(title=None)
    cb = D("DiscountBand", "Category").groupby(["Category", "DiscountBand"], observed=True)         .agg(R=("Revenue", "sum"), P=("Profit", "sum")).reset_index()
    cb["Margin %"] = 100 * cb["P"] / cb["R"]; cb["DiscountBand"] = cb["DiscountBand"].astype(str)
    f3 = px.line(cb, x="DiscountBand", y="Margin %", color="Category", markers=True, custom_data=["Category"],
                 color_discrete_map=CATEGORY_COLORS, title="Margin by discount level and category")
    f3.update_yaxes(title=None, ticksuffix="%"); f3.update_xaxes(title=None)
    mb = D("Month").groupby("Month").agg(Disc=("Discount", "mean"), R=("Revenue", "sum"), P=("Profit", "sum")).reset_index()
    mb["Margin %"] = 100 * mb["P"] / mb["R"]
    f4 = px.line(mb, x="Month", y=["Disc", "Margin %"], markers=True, title="Average discount vs margin over time")
    f4.for_each_trace(lambda t: t.update(name={"Disc": "Avg discount %", "Margin %": "Margin %"}[t.name]))
    f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    bb = bands(d).set_index("DiscountBand")["Margin %"]
    return [
        cards,
        insight(f"Margin falls from {bb.iloc[0]:.1f}% at the lowest discount level shown to {bb.iloc[-1]:.1f}% at the highest, "
                "but bigger discounts barely increase units per order. Deep discounts are mostly giving away profit."),
        html.Div(className="grid", children=[
            xchart(f1, "DiscountBand:x", "dc-margin", xf, legend=False),
            xchart(f2, "DiscountBand:x", "dc-units", xf, legend=False),
            xchart(f3, "DiscountBand:x|Category:c0", "dc-cat", xf),
            xchart(f4, "Month:x", "dc-month", xf),
        ]),
    ]
