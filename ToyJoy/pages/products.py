import dash
from dash import html, callback, Output, dash_table
import plotly.express as px
from ToyJoy.shell import FILTERS
from ToyJoy.data import by_product, STATUS
from ToyJoy.helpers import tj, data, CAT_COLORS, STATUS_COLORS
from common.ui import chart, page_header, insight, empty_figure, inr, TABLE_CELL, TABLE_HEADER, TABLE_HOVER

dash.register_page(__name__, path="/toyjoy/products", name="Products & stores", order=6, icon="▤")

layout = html.Div([
    page_header("Products and stores", "Revenue contribution, turnover and stock health by product and store."),
    html.Div(id="tj-pr-body"),
])


@callback(Output("tj-pr-body", "children"), *FILTERS)
def update(start, end, cats, stores, xf):
    base, d, D = data(start, end, cats, stores, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    p = by_product(D("Product", "Status"))
    p["Status"] = p["ProductName"].map(STATUS)
    pr = p.sort_values("Revenue", ascending=False).copy()
    pr["Cumulative %"] = pr["Revenue"].cumsum() / pr["Revenue"].sum() * 100
    f1 = px.bar(pr, x="ProductName", y="Revenue share %", color="Category", color_discrete_map=CAT_COLORS,
                title="Revenue contribution by product (Pareto)")
    f1.add_scatter(x=pr["ProductName"], y=pr["Cumulative %"], mode="lines+markers", name="Cumulative %", line=dict(color="#F5E50A"))
    f1.update_yaxes(title=None, ticksuffix="%"); f1.update_xaxes(title=None, tickangle=-60, tickfont=dict(size=9), categoryorder="array",
                                                                 categoryarray=pr["ProductName"].tolist())
    st = D("Status").drop_duplicates("ProductName")[["ProductName"]].assign(Status=lambda x: x["ProductName"].map(STATUS))
    sc = st.groupby("Status").size().rename("Products").reset_index()
    f2 = px.pie(sc, names="Status", values="Products", hole=.55, color="Status", color_discrete_map=STATUS_COLORS, title="Stock health of products")
    s = D("Store").copy()
    weeks = s["Date"].nunique()
    sg = s.groupby("StoreID").agg(Revenue=("Revenue", "sum"), Units=("UnitsSold", "sum"), so=("Stockout", "mean")).reset_index()
    inv = s.groupby(["StoreID", "Date"])["UnitsInStock"].sum().groupby("StoreID").mean()
    sg["Turnover"] = sg["Units"] * 52 / weeks / sg["StoreID"].map(inv)
    f3 = px.bar(sg.sort_values("Revenue"), x="Revenue", y="StoreID", orientation="h", text_auto=".3s", title="Revenue by store")
    f3.update_traces(marker_color="#00FFA3"); f3.update_xaxes(title=None, tickprefix="₹"); f3.update_yaxes(title=None)
    ch = D("Channel", "Month").groupby(["Month", "Channel"])["Revenue"].sum().reset_index()
    f4 = px.line(ch, x="Month", y="Revenue", color="Channel", markers=True, color_discrete_map={"Online": "#00D1FF", "Retail": "#39FF14"},
                 custom_data=["Channel"], title="Monthly revenue: online vs retail stores")
    f4.update_yaxes(title=None, tickprefix="₹"); f4.update_xaxes(title=None)
    t = p.sort_values("Revenue", ascending=False)[["ProductName", "Category", "Status", "Units", "Revenue", "Profit", "Turnover", "Weeks of cover", "Stockout %"]].copy()
    t["Revenue"] = t["Revenue"].map(inr); t["Profit"] = t["Profit"].map(inr)
    t["Turnover"] = t["Turnover"].map(lambda v: f"{v:.1f}×"); t["Weeks of cover"] = t["Weeks of cover"].map(lambda v: f"{v:.1f}")
    t["Stockout %"] = t["Stockout %"].map(lambda v: f"{v:.1f}%"); t["Units"] = t["Units"].map(lambda v: f"{int(v):,}")
    table = html.Div(className="card full", children=[
        html.H3("Product scorecard"),
        dash_table.DataTable(t.to_dict("records"), [{"name": c, "id": c} for c in t.columns], page_size=12, sort_action="native",
                             style_cell=TABLE_CELL, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER + [
                                 {"if": {"filter_query": '{Status} = "Overstocked"', "column_id": "Status"}, "color": "#FF8A3D", "fontWeight": "700"},
                                 {"if": {"filter_query": '{Status} = "Stockout-prone"', "column_id": "Status"}, "color": "#FF8296", "fontWeight": "700"}]),
    ])
    n80 = int((pr["Cumulative %"] < 80).sum()) + 1
    on = ch.groupby("Channel")["Revenue"].sum()
    return [
        insight(f"{n80} of {len(pr)} products make 80% of revenue. Online is the biggest single location "
                f"({100 * on.get('Online', 0) / on.sum():.0f}% of revenue) and grows about 20% a year, so its stock needs to grow with it."),
        html.Div(className="grid", children=[
            tj(f1, "Product:x", "tj-pr-pareto", xf, "full", 400),
            tj(f2, "Status:label", "tj-pr-status", xf),
            tj(f3, "Store:y", "tj-pr-store", xf, legend=False),
            tj(f4, "Month:x|Channel:c0", "tj-pr-channel", xf, "full", 320),
            table,
        ]),
    ]
