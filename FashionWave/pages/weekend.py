import dash
from dash import html, callback, Input, Output
import plotly.express as px
from FashionWave.data import filtered, avg_daily_sales, apply_xf
from FashionWave.components import chart, xchart, page_header, insight, kpi, inr, WEEKEND_COLORS, empty_figure

dash.register_page(__name__, path="/fashionwave/weekend", name="Weekend vs weekday", order=2, icon="◐")

layout = html.Div([
    page_header("Weekend vs weekday", "Why weekend sales are flat, and what is different about weekend shoppers."),
    html.Div(id="wk-body"),
])


@callback(Output("wk-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"), Input("xf", "data"))
def update(start, end, stores, cats, xf):
    base = filtered(start, end, stores, cats)
    d = apply_xf(base, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    D = lambda *dims: apply_xf(base, xf, exclude=dims)
    dd = D("DayType", "DayName")
    ads = avg_daily_sales(dd)
    ratio = ads.get("Weekend", 0) / ads.get("Weekday", 1) if ads.get("Weekday", 0) else 0
    g = dd.groupby("DayType").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                  Discount=("Discount", "mean"), Invoices=("InvoiceNo", "nunique"))
    g["Margin"] = 100 * g["Profit"] / g["Revenue"]; g["AOV"] = g["Revenue"] / g["Invoices"]
    get = lambda r, c, f: f(g.loc[r, c]) if r in g.index else "–"
    target = ads.get("Weekend", 0) * 1.15  # business goal: +15% weekend sales
    cards = html.Div(className="kpi-row", children=[
        kpi("Avg weekday sales / day", inr(ads.get("Weekday", 0))),
        kpi("Avg weekend sales / day", inr(ads.get("Weekend", 0)), f"target +15% = {inr(target)}"),
        kpi("Weekend ÷ weekday", f"{ratio:.2f}×", "avg daily sales", "bad" if ratio < 1.1 else "good"),
        kpi("Avg discount", f"{get('Weekend','Discount',lambda v: f'{v:.1f}%')} vs {get('Weekday','Discount',lambda v: f'{v:.1f}%')}", "weekend vs weekday"),
        kpi("Margin", f"{get('Weekend','Margin',lambda v: f'{v:.1f}%')} vs {get('Weekday','Margin',lambda v: f'{v:.1f}%')}", "weekend vs weekday"),
        kpi("AOV", f"{get('Weekend','AOV',inr)} vs {get('Weekday','AOV',inr)}", "weekend vs weekday"),
    ])
    daily = D("DayName", "DayType").groupby(["Day", "DayName"], observed=True)["Revenue"].sum().reset_index()
    dow = daily.groupby("DayName", observed=True)["Revenue"].mean().reset_index()
    dow["Type"] = dow["DayName"].astype(str).isin(["Saturday", "Sunday"]).map({True: "Weekend", False: "Weekday"})
    f1 = px.bar(dow, x="DayName", y="Revenue", color="Type", color_discrete_map=WEEKEND_COLORS,
                title="Average sales by day of week", text_auto=".3s")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    md = D("Month", "DayType").groupby(["Month", "Day", "DayType"])["Revenue"].sum().reset_index()           .groupby(["Month", "DayType"])["Revenue"].mean().reset_index()
    f2 = px.line(md, x="Month", y="Revenue", color="DayType", markers=True, color_discrete_map=WEEKEND_COLORS,
                 custom_data=["DayType"], title="Average daily sales by month: weekday vs weekend")
    f2.update_yaxes(title=None, tickprefix="₹"); f2.update_xaxes(title=None)
    inv = D("DayType", "CustomerType").drop_duplicates("InvoiceNo")
    mix = inv.groupby(["DayType", "CustomerType"]).size().reset_index(name="Invoices")
    mix["Share %"] = 100 * mix["Invoices"] / mix.groupby("DayType")["Invoices"].transform("sum")
    f3 = px.bar(mix, x="DayType", y="Share %", color="CustomerType", barmode="stack", text_auto=".0f",
                custom_data=["CustomerType"], title="Customer mix (share of transactions)")
    f3.update_yaxes(title=None, ticksuffix="%"); f3.update_xaxes(title=None)
    band = D("DayType", "DiscountBand").groupby(["DayType", "DiscountBand"], observed=True)["Revenue"].sum().reset_index()
    band["Share %"] = 100 * band["Revenue"] / band.groupby("DayType")["Revenue"].transform("sum")
    band["DiscountBand"] = band["DiscountBand"].astype(str)
    f4 = px.bar(band, x="DayType", y="Share %", color="DiscountBand", barmode="stack", text_auto=".0f",
                custom_data=["DiscountBand"], title="Sales by discount level (share of revenue)")
    f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    return [
        cards,
        insight(f"Weekends earn {ratio:.2f}× weekday sales per day, even with deeper discounts. Weekends also bring "
                "fewer returning customers, so the discounts are giving away margin without growing sales."),
        html.Div(className="grid", children=[
            xchart(f1, "DayName:x", "wk-dow", xf), xchart(f2, "Month:x|DayType:c0", "wk-month", xf),
            xchart(f3, "DayType:x|CustomerType:c0", "wk-mix", xf),
            xchart(f4, "DayType:x|DiscountBand:c0", "wk-band", xf),
        ]),
    ]
