import dash
from dash import html, callback, Input, Output
import plotly.express as px
from data import filtered, kpis
from components import kpi, style, chart, inr, page_header, insight, CATEGORY_COLORS, empty_figure

dash.register_page(__name__, path="/", name="Overview", order=0, icon="◎")

layout = html.Div([
    page_header("Business overview", "Headline KPIs for sales, profit and customer spend across all stores."),
    html.Div(id="ov-body"),
])


@callback(Output("ov-body", "children"), Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"))
def update(start, end, stores, cats):
    d = filtered(start, end, stores, cats)
    if d.empty:
        return chart(empty_figure(), "full")
    k = kpis(d)
    cards = html.Div(className="kpi-row", children=[
        kpi("Total sales", inr(k["revenue"]), f"{k['invoices']:,} transactions"),
        kpi("Profit", inr(k["profit"]), f"{k['margin']:.1f}% margin"),
        kpi("Avg order value", inr(k["aov"]), "revenue per transaction"),
        kpi("Units sold", f"{k['units']:,}", "all products"),
        kpi("Avg weekly sales / store", inr(k["weekly_store_sales"]), "per store per week"),
        kpi("Weekend ÷ weekday", f"{k['wk_ratio']:.2f}×", "avg daily sales",
            "bad" if k["wk_ratio"] < 1.1 else "good"),
    ])
    m = d.groupby("Month")[["Revenue", "Profit"]].sum().reset_index()
    f1 = px.line(m, x="Month", y=["Revenue", "Profit"], markers=True, title="Monthly sales and profit")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    c = d.groupby("Category")[["Revenue", "Profit"]].sum().reset_index().sort_values("Revenue")
    f2 = px.bar(c, x="Revenue", y="Category", orientation="h", color="Category",
                color_discrete_map=CATEGORY_COLORS, title="Sales by category", text_auto=".3s")
    f2.update_xaxes(title=None, tickprefix="₹"); f2.update_yaxes(title=None)
    pm = d.groupby("PaymentMode")["Revenue"].sum().reset_index()
    f3 = px.pie(pm, names="PaymentMode", values="Revenue", hole=0.55, title="Sales by payment mode")
    peak = m.loc[m["Revenue"].idxmax(), "Month"].strftime("%b %Y")
    return [
        cards,
        insight(f"Weekend days earn {k['wk_ratio']:.2f}× a weekday's sales, so weekends are not adding the lift "
                f"a retail chain would normally expect. Peak month: {peak} (festive season)."),
        html.Div(className="grid", children=[
            chart(style(f1, 360), "full"),
            chart(style(f2, legend=False)),
            chart(style(f3)),
        ]),
    ]
