import dash
from dash import html, callback, Output
import plotly.express as px
from plotly.subplots import make_subplots
from ToyJoy.shell import FILTERS
from ToyJoy.data import kpis, by_product
from ToyJoy.helpers import tj, data, CAT_COLORS
from common.ui import kpi, chart, inr, page_header, insight, empty_figure

dash.register_page(__name__, path="/toyjoy", name="Overview", order=0, icon="◎")

layout = html.Div([
    page_header("Inventory overview", "Sales, stock levels, turnover and stockouts across ToyJoy stores and online (weekly data, 3 years)."),
    html.Div(id="tj-ov-body"),
])


@callback(Output("tj-ov-body", "children"), *FILTERS)
def update(start, end, cats, stores, xf):
    base, d, D = data(start, end, cats, stores, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    k = kpis(d)
    cards = html.Div(className="kpi-row", children=[
        kpi("Revenue", inr(k["revenue"]), f"{k['units']:,} units sold"),
        kpi("Avg inventory value", inr(k["avg_inv_value"]), f"{k['avg_inv_units']:,.0f} units on hand"),
        kpi("Inventory turnover", f"{k['turnover']:.1f}× / yr", f"{k['weeks_cover']:.1f} weeks of cover"),
        kpi("Stockout rate", f"{k['stockout_rate']:.1f}%", "product-store weeks at zero stock", "bad" if k["stockout_rate"] > 2 else "good"),
        kpi("Lost sales (est.)", inr(k["lost_revenue"]), f"{k['lost_units']:,.0f} units", "bad"),
        kpi("Holding cost (est.)", inr(k["carry_cost"]), "25% of inventory value per year", "bad"),
    ])
    m = D("Month").groupby("Month").agg(Revenue=("Revenue", "sum"), Units=("UnitsSold", "sum")).reset_index()
    inv = D("Month").groupby(["Month", "Date"])["StockValue"].sum().groupby("Month").mean().rename("Inventory value").reset_index()
    m = m.merge(inv, on="Month")
    f1 = px.line(m, x="Month", y=["Revenue", "Inventory value"], markers=True, title="Monthly revenue vs average inventory value",
                 color_discrete_map={"Revenue": "#39FF14", "Inventory value": "#FF8A3D"})
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    p = by_product(D("Category"))
    c = p.groupby("Category").agg(Revenue=("Revenue", "sum"), Units=("Units", "sum"), AvgStock=("AvgStock", "sum")).reset_index()
    weeks = d["Date"].nunique()
    c["Turnover"] = c["Units"] * 52 / weeks / c["AvgStock"]
    f2 = px.bar(c, x="Category", y="Revenue", color="Category", color_discrete_map=CAT_COLORS, text_auto=".3s", title="Revenue by category")
    f2.update_yaxes(title=None, tickprefix="₹"); f2.update_xaxes(title=None)
    f3 = px.bar(c.sort_values("Turnover"), x="Category", y="Turnover", color="Category", color_discrete_map=CAT_COLORS, text_auto=".1f",
                title="Inventory turnover by category (times per year)")
    f3.update_yaxes(title=None); f3.update_xaxes(title=None)
    so = D("Season").groupby("Season").agg(rate=("Stockout", "mean")).reset_index()
    so["Stockout %"] = 100 * so["rate"]
    f4 = px.bar(so.sort_values("Stockout %", ascending=False), x="Season", y="Stockout %", text_auto=".1f",
                title="Stockout rate by season")
    f4.update_traces(marker_color="#FF4F6D"); f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    s = so.set_index("Season")["Stockout %"]
    worst = s.idxmax()
    return [
        cards,
        insight(f"Stock turns {k['turnover']:.1f} times a year, but problems cluster: stockouts hit {s.max():.1f}% of weeks in {worst} "
                f"against {s.get('Diwali', 0):.1f}% at Diwali (which gets a pre-season buy). Estimated lost sales: {inr(k['lost_revenue'])}; "
                f"holding the average {inr(k['avg_inv_value'])} of stock costs about {inr(k['carry_cost'])}."),
        html.Div(className="grid", children=[
            tj(f1, "Month:x", "tj-ov-month", xf, "full", 340),
            tj(f2, "Category:x", "tj-ov-cat", xf, legend=False),
            tj(f3, "Category:x", "tj-ov-turn", xf, legend=False),
            tj(f4, "Season:x", "tj-ov-season", xf, legend=False),
            html.Div(className="card half", children=[
                html.H3("How the KPIs are defined"),
                html.Ul([
                    html.Li("Inventory turnover = units sold per year ÷ average units in stock. Weeks of cover = average stock ÷ average weekly sales."),
                    html.Li("Stockout rate = share of product-store weeks that ended with zero stock."),
                    html.Li("Lost sales = in stockout weeks, the usual sales of that product, store, season and year minus what was sold."),
                    html.Li("Excess inventory = stock above the next 13 weeks of demand (plus a buffer), valued at unit cost."),
                    html.Li("Holding cost = 25% of average inventory value per year (storage, capital, damage)."),
                ]),
            ]),
        ]),
    ]
