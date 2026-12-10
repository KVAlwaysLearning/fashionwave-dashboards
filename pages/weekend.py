import dash
from dash import html, callback, Input, Output
import plotly.express as px
from data import filtered, avg_daily_sales, margin
from components import style, chart, page_header, insight, kpi, inr, WEEKEND_COLORS, empty_figure

dash.register_page(__name__, path="/weekend", name="Weekend vs weekday", order=2, icon="◐")

layout = html.Div([
    page_header("Weekend vs weekday", "Why weekend sales are flat, and what is different about weekend shoppers."),
    html.Div(id="wk-body"),
])


@callback(Output("wk-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"))
def update(start, end, stores, cats):
    d = filtered(start, end, stores, cats)
    if d.empty:
        return chart(empty_figure(), "full")
    ads = avg_daily_sales(d)
    ratio = ads.get("Weekend", 0) / ads.get("Weekday", 1)
    g = d.groupby("DayType").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"),
                                Discount=("Discount", "mean"), Invoices=("InvoiceNo", "nunique"))
    g["Margin"] = 100 * g["Profit"] / g["Revenue"]; g["AOV"] = g["Revenue"] / g["Invoices"]
    target = ads.get("Weekend", 0) * 1.15  # business goal: +15% weekend sales
    cards = html.Div(className="kpi-row", children=[
        kpi("Avg weekday sales / day", inr(ads.get("Weekday", 0))),
        kpi("Avg weekend sales / day", inr(ads.get("Weekend", 0)), f"target +15% = {inr(target)}"),
        kpi("Weekend ÷ weekday", f"{ratio:.2f}×", "avg daily sales", "bad" if ratio < 1.1 else "good"),
        kpi("Avg discount", f"{g.loc['Weekend','Discount']:.1f}% vs {g.loc['Weekday','Discount']:.1f}%", "weekend vs weekday"),
        kpi("Margin", f"{g.loc['Weekend','Margin']:.1f}% vs {g.loc['Weekday','Margin']:.1f}%", "weekend vs weekday"),
        kpi("AOV", f"{inr(g.loc['Weekend','AOV'])} vs {inr(g.loc['Weekday','AOV'])}", "weekend vs weekday"),
    ])
    daily = d.groupby(["Day", "DayName"], observed=True)["Revenue"].sum().reset_index()
    dow = daily.groupby("DayName", observed=True)["Revenue"].mean().reset_index()
    dow["Type"] = dow["DayName"].astype(str).isin(["Saturday", "Sunday"]).map({True: "Weekend", False: "Weekday"})
    f1 = px.bar(dow, x="DayName", y="Revenue", color="Type", color_discrete_map=WEEKEND_COLORS,
                title="Average sales by day of week", text_auto=".3s")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    md = d.groupby(["Month", "Day", "DayType"])["Revenue"].sum().reset_index()           .groupby(["Month", "DayType"])["Revenue"].mean().reset_index()
    f2 = px.line(md, x="Month", y="Revenue", color="DayType", markers=True, color_discrete_map=WEEKEND_COLORS,
                 title="Average daily sales by month: weekday vs weekend")
    f2.update_yaxes(title=None, tickprefix="₹"); f2.update_xaxes(title=None)
    mix = d.drop_duplicates("InvoiceNo").groupby(["DayType", "CustomerType"]).size().reset_index(name="Invoices")
    mix["Share %"] = 100 * mix["Invoices"] / mix.groupby("DayType")["Invoices"].transform("sum")
    f3 = px.bar(mix, x="DayType", y="Share %", color="CustomerType", barmode="stack", text_auto=".0f",
                title="Customer mix (share of transactions)")
    f3.update_yaxes(title=None, ticksuffix="%"); f3.update_xaxes(title=None)
    band = d.groupby(["DayType", "DiscountBand"], observed=True)["Revenue"].sum().reset_index()
    band["Share %"] = 100 * band["Revenue"] / band.groupby("DayType")["Revenue"].transform("sum")
    f4 = px.bar(band, x="DayType", y="Share %", color="DiscountBand", barmode="stack", text_auto=".0f",
                title="Sales by discount level (share of revenue)")
    f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    return [
        cards,
        insight(f"Weekends earn {ratio:.2f}× weekday sales per day, even with deeper discounts "
                f"({g.loc['Weekend','Discount']:.1f}% vs {g.loc['Weekday','Discount']:.1f}%). Weekends also bring in fewer "
                "returning customers, so the discounts are giving away margin without growing sales."),
        html.Div(className="grid", children=[
            chart(style(f1)), chart(style(f2)), chart(style(f3)), chart(style(f4)),
        ]),
    ]
