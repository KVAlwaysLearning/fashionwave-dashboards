import dash
from dash import html, callback, Output, dash_table
from itertools import combinations
from collections import Counter
import pandas as pd
import plotly.express as px
from TastyBites.shell import FILTERS
from TastyBites.data import by_product
from TastyBites.helpers import tb, data, CAT_COLORS
from common.ui import chart, page_header, insight, empty_figure, inr, kpi, style, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/tastybites/bundles", name="Bundles & promotions", order=5, icon="✚")

layout = html.Div([
    page_header("Bundles and promotions", "What customers buy together, and bundles that pair low-margin favourites with high-margin add-ons."),
    html.Div(id="tb-bd-body"),
])


def pairs(d):
    baskets = d.groupby("OrderID")["ProductName"].apply(lambda s: sorted(set(s)))
    c = Counter(p for b in baskets if len(b) > 1 for p in combinations(b, 2))
    anchor_orders = Counter(n for b in baskets for n in b)
    rows = []
    for (a, b), n in c.most_common(40):
        rows.append({"Pair": f"{a} + {b}", "A": a, "B": b, "Orders": n,
                     "Attach rate": 100 * n / min(anchor_orders[a], anchor_orders[b])})
    return pd.DataFrame(rows), baskets


@callback(Output("tb-bd-body", "children"), *FILTERS)
def update(start, end, cats, prods, xf):
    base, d, D = data(start, end, cats, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    pr, baskets = pairs(d)
    o = d.groupby("OrderID").agg(R=("Revenue", "sum"), P=("Profit", "sum"), n=("ProductName", "nunique"),
                                 bev=("Category", lambda s: (s == "Beverages").any()))
    o["Basket"] = o["n"].clip(upper=4).map({1: "1 item", 2: "2 items", 3: "3 items", 4: "4+ items"})
    bs = o.groupby("Basket").agg(AOV=("R", "mean"), Orders=("R", "size"), P=("P", "sum"), R=("R", "sum")).reset_index()
    bs["Margin %"] = 100 * bs["P"] / bs["R"]
    single = 100 * (o["n"] == 1).mean()
    if pr.empty:
        pr = pd.DataFrame({"Pair": [], "Orders": [], "Attach rate": []})
    f1 = px.bar(pr.head(12).sort_values("Orders"), x="Orders", y="Pair", orientation="h", text_auto=",",
                title="Most frequent product pairs")
    f1.update_traces(marker_color="#00D1FF"); f1.update_xaxes(title=None); f1.update_yaxes(title=None, tickfont=dict(size=10))
    f2 = px.bar(bs, x="Basket", y="AOV", text_auto=".0f", title="Average order value by basket size")
    f2.update_traces(marker_color="#39FF14"); f2.update_yaxes(title=None, tickprefix="₹"); f2.update_xaxes(title=None)
    p = by_product(d).set_index("ProductName")
    sug = [("Veg Burger", ["French Fries", "Iced Tea"], "Burger meal with Iced Tea instead of Cola"),
           ("Chicken Biryani", ["Mango Lassi"], "Biryani + Lassi combo"),
           ("Margherita Pizza", ["Garlic Bread", "Virgin Mojito"], "Pizza night box"),
           ("French Fries", ["Cold Coffee"], "Fries + Cold Coffee snack deal"),
           ("Samosa (2 pc)", ["Masala Chai"], "Chai-time combo"),
           ("Veg Thali", ["Chocolate Brownie"], "Thali + dessert")]
    rows = []
    for anchor, adds, label in sug:
        items = [anchor] + adds
        if not all(i in p.index for i in items):
            continue
        price = sum(p.loc[i, "Revenue"] / p.loc[i, "Units"] / (1 - p.loc[i, "AvgDiscount"] / 100) for i in items)
        cost = sum((p.loc[i, "Revenue"] - p.loc[i, "Profit"]) / p.loc[i, "Units"] for i in items)
        bundle_price = price * 0.9
        rows.append({"Bundle": label, "Items": " + ".join(items), "List price": f"₹{price:,.0f}",
                     "Bundle price (10% off)": f"₹{bundle_price:,.0f}",
                     "Anchor margin today": f"{p.loc[anchor, 'Margin %']:.0f}%",
                     "Bundle margin": f"{100*(bundle_price-cost)/bundle_price:.0f}%"})
    sb = pd.DataFrame(rows, columns=["Bundle", "Items", "List price", "Bundle price (10% off)", "Anchor margin today", "Bundle margin"])
    table = html.Div(className="card full", children=[
        html.H3("Suggested bundles: pair a thin-margin favourite with a high-margin add-on"),
        dash_table.DataTable(sb.to_dict("records"), [{"name": c, "id": c} for c in sb.columns],
                             fill_width=True,
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
        html.P("Bundle price = list prices of the items minus 10%. Margin uses average cost per unit. A bundle replaces item-level "
               "discounts of 15–25% on the anchor product.", className="muted"),
    ])
    bevshare = 100 * o["bev"].mean()
    aov_bev = o.loc[o["bev"], "R"].mean(); aov_nobev = o.loc[~o["bev"], "R"].mean()
    cards = html.Div(className="kpi-row", children=[
        kpi("Single-item orders", f"{single:.0f}%", "room to grow baskets"),
        kpi("Orders with a beverage", f"{bevshare:.0f}%", f"AOV {inr(aov_bev)} vs {inr(aov_nobev)}"),
        kpi("Top pair", pr.iloc[0]["Pair"] if len(pr) else "–", f"{int(pr.iloc[0]['Orders']):,} orders" if len(pr) else ""),
    ])
    return [
        cards,
        insight("Customers already pair burgers with fries and cola, and biryani or pizza with a drink or side. Replacing deep "
                "discounts on the anchor item with a bundle that adds a high-margin drink or dessert keeps the deal and protects margin."),
        html.Div(className="grid", children=[
            chart(style(f1, 420, legend=False), "half"),
            chart(style(f2, 420, legend=False), "half"),
            table,
        ]),
    ]
