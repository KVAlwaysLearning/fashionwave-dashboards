import dash
from dash import html, callback, Output
import plotly.express as px
from TastyBites.shell import FILTERS
from TastyBites.data import kpis
from TastyBites.helpers import tb, data, CAT_COLORS
from common.ui import kpi, chart, inr, page_header, insight, empty_figure

dash.register_page(__name__, path="/tastybites", name="Overview", order=0, icon="◎")

layout = html.Div([
    page_header("Profitability overview", "Revenue, profit, margin and order value across the TastyBites menu."),
    html.Div(id="tb-ov-body"),
])


@callback(Output("tb-ov-body", "children"), *FILTERS)
def update(start, end, cats, prods, xf):
    base, d, D = data(start, end, cats, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    k = kpis(d)
    cards = html.Div(className="kpi-row", children=[
        kpi("Revenue", inr(k["revenue"]), f"{k['orders']:,} orders"),
        kpi("Profit", inr(k["profit"]), f"{k['margin']:.1f}% margin"),
        kpi("Avg order value", inr(k["aov"]), "revenue per order"),
        kpi("Units sold", f"{k['units']:,}", "all menu items"),
        kpi("Profit lost to discounts", inr(k["discount_given"]), f"margin {k['margin_before_discount']:.1f}% → {k['margin']:.1f}%", "bad"),
        kpi("Discounts above 25%", f"{k['breaches']:,}", "order lines breaking policy", "bad" if k["breaches"] else "good"),
    ])
    m = D("Month").groupby("Month")[["Revenue", "Profit"]].sum().reset_index()
    f1 = px.line(m, x="Month", y=["Revenue", "Profit"], markers=True, title="Monthly revenue and profit")
    f1.update_yaxes(title=None, tickprefix="₹"); f1.update_xaxes(title=None)
    c = D("Category").groupby("Category")[["Revenue", "Profit"]].sum().reset_index()
    c["Margin %"] = 100 * c["Profit"] / c["Revenue"]
    cl = c.melt(id_vars="Category", value_vars=["Revenue", "Profit"], var_name="Measure")
    f2 = px.bar(cl, x="Category", y="value", color="Measure", barmode="group", text_auto=".3s", title="Revenue and profit by category")
    f2.update_yaxes(title=None, tickprefix="₹"); f2.update_xaxes(title=None)
    f3 = px.pie(c, names="Category", values="Profit", hole=0.55, color="Category", color_discrete_map=CAT_COLORS,
                title="Share of total profit by category")
    ct = D("CustomerType").groupby("CustomerType").agg(R=("Revenue", "sum"), O=("OrderID", "nunique")).reset_index()
    ct["AOV"] = ct["R"] / ct["O"]
    f4 = px.bar(ct, x="CustomerType", y="AOV", text_auto=".0f", title="Average order value by customer type")
    f4.update_traces(marker_color="#00FFA3"); f4.update_yaxes(title=None, tickprefix="₹"); f4.update_xaxes(title=None)
    cc = c.set_index("Category")
    top = cc["Revenue"].idxmax(); best = cc["Margin %"].idxmax()
    return [
        cards,
        insight(f"{top} bring in the most revenue, but {best} earn the best margin ({cc.loc[best, 'Margin %']:.0f}%). "
                f"Discounts cost {inr(k['discount_given'])} in profit, cutting the margin from "
                f"{k['margin_before_discount']:.1f}% to {k['margin']:.1f}%."),
        html.Div(className="grid", children=[
            tb(f1, "Month:x", "tb-ov-month", xf, "full", 340),
            tb(f2, "Category:x", "tb-ov-cat", xf),
            tb(f3, "Category:label", "tb-ov-share", xf),
            tb(f4, "CustomerType:x", "tb-ov-cust", xf, legend=False),
            html.Div(className="card half", children=[
                html.H3("How the KPIs are defined"),
                html.Ul([
                    html.Li("Revenue = Quantity × UnitPrice × (1 − Discount ÷ 100)."),
                    html.Li("Profit = Revenue − Quantity × CostPerUnit (delivery costs not included)."),
                    html.Li("Profit margin = Profit ÷ Revenue. Contribution = product profit ÷ total profit."),
                    html.Li("Discount impact = discount given (gross − net revenue), which is profit lost, since cost doesn't change."),
                    html.Li("Average order value = Revenue ÷ unique orders."),
                ]),
            ]),
        ]),
    ]
