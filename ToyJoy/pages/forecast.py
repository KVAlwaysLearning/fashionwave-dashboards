import dash
from dash import html, callback, Output, dash_table
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from ToyJoy.shell import FILTERS
from ToyJoy.data import forecast, backtest, DF, EXCESS
from ToyJoy.helpers import data, CAT_COLORS
from common.ui import chart, style, page_header, insight, empty_figure, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/toyjoy/forecast", name="Demand forecast", order=4, icon="↗")

FC = forecast(horizon=26)                  # Dec 2026 – May 2027
FC["Month"] = FC["Date"].dt.to_period("M").dt.to_timestamp()
BT, BT_TOT, MAPE = backtest()

layout = html.Div([
    page_header("Demand forecast", "Next 6 months (Dec 2026 – May 2027) by month, category and product, from seasonal indices and recent trend."),
    html.Div(id="tj-fc-body"),
])


@callback(Output("tj-fc-body", "children"), *FILTERS)
def update(start, end, cats, stores, xf):
    base, d, D = data(start, end, cats, stores, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    prods, sts = set(d["ProductID"]), set(d["StoreID"])
    f = FC[FC["ProductID"].isin(prods) & FC["StoreID"].isin(sts)]
    hist = d.groupby(["Month", "Category"])["Demand"].sum().reset_index().assign(Type="Actual")
    fut = f.groupby(["Month", "Category"])["Forecast"].sum().rename("Demand").reset_index().assign(Type="Forecast")
    both = pd.concat([hist, fut])
    f1 = go.Figure()
    for c, g in both.groupby("Category"):
        a, b = g[g["Type"] == "Actual"], g[g["Type"] == "Forecast"]
        f1.add_scatter(x=a["Month"], y=a["Demand"], mode="lines", name=c, line=dict(color=CAT_COLORS[c]))
        f1.add_scatter(x=b["Month"], y=b["Demand"], mode="lines+markers", name=f"{c} (forecast)", line=dict(color=CAT_COLORS[c], dash="dot"))
    f1.update_layout(title="Monthly demand: actual and forecast by category (units)")
    f2 = px.line(BT_TOT.melt(id_vars="Month", var_name="Series", value_name="Units"), x="Month", y="Units", color="Series", markers=True,
                 color_discrete_map={"Forecast": "#F5E50A", "Actual": "#39FF14"},
                 title=f"Backtest: Year 3 forecast from Years 1–2 vs actual (error {MAPE:.1f}% by month and category)")
    f2.update_yaxes(title=None); f2.update_xaxes(title=None)
    hol = f[f["Date"] <= "2027-02-28"].groupby(["ProductID", "ProductName"])["Forecast"].sum().rename("Forecast Dec–Feb").reset_index()
    ex = EXCESS.set_index("ProductID")
    hol["Stock now"] = hol["ProductID"].map(ex["Stock now"])
    ly = DF[(DF["Date"] > "2025-11-30") & (DF["Date"] <= "2026-02-28") & DF["ProductID"].isin(prods) & DF["StoreID"].isin(sts)] \
        .groupby("ProductID")["Demand"].sum()
    hol["Last year Dec–Feb"] = hol["ProductID"].map(ly)
    hol["Change vs last year"] = 100 * (hol["Forecast Dec–Feb"] / hol["Last year Dec–Feb"] - 1)
    hol["Buy / (surplus)"] = hol["Forecast Dec–Feb"] + hol["ProductID"].map(ex["Safety stock"]) - hol["Stock now"]
    t = hol.sort_values("Change vs last year", ascending=False).drop(columns="ProductID")
    for c in ["Forecast Dec–Feb", "Last year Dec–Feb", "Stock now", "Buy / (surplus)"]:
        t[c] = t[c].round().astype(int)
    t["Change vs last year"] = t["Change vs last year"].map(lambda v: f"{v:+.0f}%")
    table = html.Div(className="card full", children=[
        html.H3("Christmas quarter plan by product (Dec 2026 – Feb 2027, all selected stores)"),
        dash_table.DataTable(t.to_dict("records"), [{"name": c, "id": c} for c in t.columns], page_size=12, sort_action="native",
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER + [
                                 {"if": {"filter_query": "{Buy / (surplus)} < 0", "column_id": "Buy / (surplus)"}, "color": "#FF8A3D", "fontWeight": "700"},
                                 {"if": {"filter_query": "{Buy / (surplus)} > 0", "column_id": "Buy / (surplus)"}, "color": "#39FF14", "fontWeight": "700"}]),
        html.P("Buy = forecast + safety stock − stock now (positive: order more; negative: surplus to sell down). Stock now is for all stores.",
               className="muted"),
    ])
    tot = f.groupby("Month")["Forecast"].sum()
    cards = html.Div(className="kpi-row", children=[
        kpi("Forecast Dec 2026 – May 2027", f"{tot.sum():,.0f} units"),
        kpi("Peak month", tot.idxmax().strftime("%b %Y"), f"{tot.max():,.0f} units"),
        kpi("Backtest error", f"{MAPE:.1f}%", "monthly, by category (Year 3)", "good" if MAPE < 10 else "bad"),
        kpi("Products to buy more", f"{int((hol['Buy / (surplus)'] > 0).sum())}", f"{int((hol['Buy / (surplus)'] < 0).sum())} with surplus"),
    ])
    return [
        cards,
        insight("The forecast multiplies each product's recent deseasonalised demand by its trend and the category's seasonal index. Tested on "
                f"Year 3 it was within {MAPE:.0f}% per month and category. December (Christmas) and May (summer holidays) are the next peaks; growing "
                "lines (Cricket Strategy, 3D STEM Robot, Galaxy Rangers) need much more stock than last year, while fading fads need almost none."),
        html.Div(className="grid", children=[chart(style(f1, 400), "full"), chart(style(f2, 340), "full"), table]),
    ]
