import dash
from dash import html, dcc, callback, Input, Output, dash_table
import numpy as np
import pandas as pd
import plotly.express as px
from TastyBites.shell import FILTERS
from TastyBites.data import DF, by_product, MAX_DATE
from TastyBites.helpers import tb, data, sensitivity_table
from common.ui import chart, page_header, insight, empty_figure, inr, kpi, style, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/tastybites/pricing", name="Price sensitivity", order=4, icon="₹")

SENS = sensitivity_table()
LAST12 = DF[DF["Day"] > pd.Timestamp(MAX_DATE) - pd.DateOffset(months=12)]
P12 = by_product(LAST12).set_index("ProductName")
overall_margin = 100 * P12["Profit"].sum() / P12["Revenue"].sum()
CANDIDATES = SENS[(SENS["Sensitivity"] == "Low sensitivity")]
CANDIDATES = CANDIDATES[CANDIDATES["ProductName"].map(P12["Margin %"]) < overall_margin]["ProductName"].tolist()

layout = html.Div([
    page_header("Price sensitivity", "Which products can take a price rise without losing much volume (customers react to changes above 10%)."),
    html.Div(id="tb-pp-body"),
    html.Div(className="card full", children=[
        html.H3("What-if: raise prices on selected products"),
        html.Div(className="whatif", children=[
            html.Div([html.Label("Products"), dcc.Dropdown(id="tb-wi-prods", options=sorted(P12.index), value=CANDIDATES, multi=True)],
                     style={"flex": 2}),
            html.Div([html.Label("Price increase"), dcc.Slider(id="tb-wi-pct", min=0, max=10, step=1, value=5,
                                                               marks={i: f"{i}%" for i in range(0, 11, 2)})], style={"flex": 1}),
        ]),
        html.Div(id="tb-wi-out"),
    ]),
])


@callback(Output("tb-pp-body", "children"), *FILTERS)
def update(start, end, cats, prods, xf):
    base, d, D = data(start, end, cats, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    names = set(d["ProductName"])
    s = SENS[SENS["ProductName"].isin(names)].copy()
    rev = s[s["Price change %"] > 0.5].copy()
    rev["Label"] = rev["ProductName"].where(rev["Volume vs trend %"] < -5, "")
    f1 = px.scatter(rev, x="Price change %", y="Volume vs trend %", color="Sensitivity", text="Label", hover_name="ProductName",
                    custom_data=["ProductName"],
                    color_discrete_map={"Price-sensitive": "#FF4F6D", "Low sensitivity": "#39FF14"},
                    title="Dec 2025 price revision: price change vs volume change (vs trend)")
    f1.update_traces(textposition="top center", marker_size=12)
    f1.add_hline(y=0, line_dash="dot", line_color="#7FA889")
    f1.update_xaxes(title="Price change", ticksuffix="%", range=[4, 12]); f1.update_yaxes(title="Volume vs trend", ticksuffix="%")
    dr = s.dropna(subset=["Discount uplift %"]).sort_values("Discount uplift %")
    f2 = px.bar(dr, x="Discount uplift %", y="ProductName", orientation="h", color="Sensitivity", custom_data=["ProductName"],
                color_discrete_map={"Price-sensitive": "#FF4F6D", "Low sensitivity": "#39FF14"},
                title="Extra units per order line at 15%+ discount")
    f2.update_xaxes(title=None, ticksuffix="%"); f2.update_yaxes(title=None, tickfont=dict(size=10))
    tbl = s[["ProductName", "Evidence", "Price change %", "Volume vs trend %", "Discount uplift %", "Sensitivity"]].copy()
    tbl["Margin"] = tbl["ProductName"].map(P12["Margin %"]).map(lambda v: f"{v:.0f}%")
    for c in ["Price change %", "Volume vs trend %", "Discount uplift %"]:
        tbl[c] = tbl[c].map(lambda v: "" if pd.isna(v) or (c == "Price change %" and abs(v) < 0.5) else f"{v:+.1f}%")
    tbl = tbl.sort_values(["Sensitivity", "ProductName"])
    table = html.Div(className="card full", children=[
        html.H3("Price sensitivity by product"),
        dash_table.DataTable(tbl.to_dict("records"), [{"name": c, "id": c} for c in tbl.columns], page_size=10,
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER,
                             style_data_conditional=TABLE_HOVER + [
                                 {"if": {"filter_query": '{Sensitivity} = "Price-sensitive"', "column_id": "Sensitivity"}, "color": "#FF8296", "fontWeight": "700"},
                                 {"if": {"filter_query": '{Sensitivity} = "Low sensitivity"', "column_id": "Sensitivity"}, "color": "#39FF14", "fontWeight": "700"}]),
    ])
    n_low = (s["Sensitivity"] == "Low sensitivity").sum()
    cards = html.Div(className="kpi-row", children=[
        kpi("Low-sensitivity products", f"{n_low}", f"of {len(s)}", "good"),
        kpi("Price-sensitive products", f"{len(s) - n_low}", "keep prices, use bundles", "bad"),
        kpi("Revised in Dec 2025", f"{len(rev)}", f"+{rev['Price change %'].min():.0f}% to +{rev['Price change %'].max():.0f}%" if len(rev) else ""),
        kpi("Suggested candidates", f"{len(CANDIDATES)}", "low sensitivity, below-average margin"),
    ])
    return [
        cards,
        insight("Most items took a 6–10% price rise in Dec 2025 with almost no loss of volume. Veg Burger (−21% vs trend), Samosa and "
                "Hakka Noodles did lose volume. Items that sell much more when discounted (burgers, fries, cola, pizza) are also price-sensitive."),
        html.Div(className="grid", children=[
            tb(f1, "ProductName:c0", "tb-pp-test", xf, height=420),
            tb(f2, "ProductName:c0", "tb-pp-disc", xf, height=420),
            table,
        ]),
    ]


@callback(Output("tb-wi-out", "children"), Input("tb-wi-prods", "value"), Input("tb-wi-pct", "value"))
def what_if(prods, pct):
    if not prods:
        return html.P("Choose at least one product.", className="muted")
    pct = (pct or 0) / 100
    rows = []
    for name in prods:
        r = P12.loc[name]
        e = float(SENS.set_index("ProductName").loc[name, "Elasticity used"])
        units, price, cost = r["Units"], r["Revenue"] / r["Units"], (r["Revenue"] - r["Profit"]) / r["Units"]
        new_units = units * (1 + e * pct)
        new_profit = new_units * (price * (1 + pct) - cost)
        rows.append({"Product": name, "Elasticity": f"{e:.2f}", "Units (12m)": f"{int(units):,}",
                     "Units after": f"{int(new_units):,}", "Profit (12m)": inr(r["Profit"]), "Profit after": inr(new_profit),
                     "Change": inr(new_profit - r["Profit"]), "_d": new_profit - r["Profit"]})
    total = sum(x["_d"] for x in rows)
    for x in rows:
        x.pop("_d")
    return [
        html.Div(className="kpi-row", children=[
            kpi("Extra profit per year", inr(total), f"{len(rows)} products at +{int(pct*100)}%", "good" if total > 0 else "bad"),
            kpi("Within policy", "Yes" if pct <= 0.10 else "No", "customers react to rises above 10%"),
        ]),
        dash_table.DataTable(rows, [{"name": c, "id": c} for c in rows[0]], style_cell=TABLE_CELL, style_header=TABLE_HEADER,
                             style_data_conditional=TABLE_HOVER),
        html.P("Based on the last 12 months. Elasticity comes from the Dec 2025 price test where available; otherwise −0.3 for "
               "low-sensitivity and −2.0 for price-sensitive items.", className="muted"),
    ]
