import dash
from dash import html, dcc, dash_table, callback, Input, Output, State
from TastyBites.data import DF, QUALITY, filtered, apply_xf
from TastyBites.shell import FILTERS
from common.ui import page_header, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER, insight

dash.register_page(__name__, path="/tastybites/dataset", name="Dataset", order=6, icon="☰")

COLUMNS = ["OrderID", "OrderDate", "ProductID", "ProductName", "Category", "Quantity", "UnitPrice", "CostPerUnit",
           "Discount", "CustomerType", "PaymentMode", "Revenue", "Profit"]
DICTIONARY = [
    ("OrderID", "Unique transaction identifier (one order can have several lines)", "String"),
    ("OrderDate", "Date and time of the order", "DateTime"), ("ProductID", "Unique product code", "String"),
    ("ProductName", "Name of the product", "String"), ("Category", "Beverages, Snacks, Meals (cleaned)", "String"),
    ("Quantity", "Number of units sold", "Integer"), ("UnitPrice", "Menu price per unit (₹)", "Float"),
    ("CostPerUnit", "Cost to produce the item (₹)", "Float"), ("Discount", "Discount applied (%)", "Float"),
    ("CustomerType", "New / Returning", "String"), ("PaymentMode", "Card / Cash / Wallet / UPI", "String"),
    ("Revenue", "Calculated: Quantity × UnitPrice × (1 − Discount/100)", "Float (derived)"),
    ("Profit", "Calculated: Revenue − Quantity × CostPerUnit", "Float (derived)"),
]
MISSING = {"Discount": QUALITY["missing_discount"], "Category": f"{QUALITY['bad_category']} inconsistent labels"}
dict_rows = [{"Column": c, "Description": t, "Data type": ty, "Issues (raw)": MISSING.get(c, 0)} for c, t, ty in DICTIONARY]

layout = html.Div([
    page_header("Dataset", "The cleaned order lines behind every TastyBites dashboard. Sidebar filters and chart selections apply here too."),
    html.Div(className="kpi-row", children=[
        kpi("Order lines", f"{QUALITY['clean_rows']:,}"), kpi("Orders", f"{DF['OrderID'].nunique():,}"),
        kpi("Products", f"{DF['ProductName'].nunique()}"), kpi("Period", "Dec 2024 – Nov 2026"),
    ]),
    html.Div(className="card full", children=[
        html.Div(className="toolbar", children=[
            html.H3("Order lines", style={"margin": 0}),
            html.Div([html.Span(id="tb-ds-count", className="muted"),
                      html.Button("⬇ Download filtered CSV", id="tb-ds-download-btn", className="neon-btn")]),
        ]),
        dash_table.DataTable(id="tb-ds-table", columns=[{"name": c, "id": c} for c in COLUMNS], page_current=0, page_size=15,
                             page_action="custom", sort_action="custom", sort_mode="single", sort_by=[],
                             style_table={"overflowX": "auto"}, style_cell=TABLE_CELL, style_header=TABLE_HEADER,
                             style_data_conditional=TABLE_HOVER + [
                                 {"if": {"filter_query": "{Discount} > 25", "column_id": "Discount"}, "color": "#FF8296", "fontWeight": "700"},
                                 {"if": {"filter_query": "{Profit} < 0", "column_id": "Profit"}, "color": "#FF8296", "fontWeight": "700"}]),
        dcc.Download(id="tb-ds-download"),
    ]),
    insight("Discounts above the 25% policy limit and loss-making lines are shown in red."),
    html.Div(className="card full", children=[
        html.H3("Data dictionary"),
        dash_table.DataTable(dict_rows, [{"name": c, "id": c} for c in dict_rows[0]], style_cell={**TABLE_CELL, "whiteSpace": "normal"},
                             style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
    ]),
])


def _view(start, end, cats, prods, xf, sort_by=None):
    d = apply_xf(filtered(start, end, cats, prods), xf)
    if sort_by:
        d = d.sort_values(sort_by[0]["column_id"], ascending=sort_by[0]["direction"] == "asc")
    out = d[COLUMNS].copy()
    out["OrderDate"] = out["OrderDate"].dt.strftime("%Y-%m-%d %H:%M")
    out[["Revenue", "Profit"]] = out[["Revenue", "Profit"]].round(2)
    return out


@callback(Output("tb-ds-table", "data"), Output("tb-ds-table", "page_count"), Output("tb-ds-count", "children"),
          Input("tb-ds-table", "page_current"), Input("tb-ds-table", "page_size"), Input("tb-ds-table", "sort_by"), *FILTERS)
def page(pc, ps, sort_by, start, end, cats, prods, xf):
    d = _view(start, end, cats, prods, xf, sort_by)
    return d.iloc[pc * ps:(pc + 1) * ps].to_dict("records"), max(1, -(-len(d) // ps)), f"{len(d):,} lines match the filters   "


@callback(Output("tb-ds-download", "data"), Input("tb-ds-download-btn", "n_clicks"),
          State("tb-dates", "start_date"), State("tb-dates", "end_date"), State("tb-cats", "value"), State("tb-prods", "value"),
          State("tbf", "data"), prevent_initial_call=True)
def download(_, start, end, cats, prods, xf):
    return dcc.send_data_frame(_view(start, end, cats, prods, xf).to_csv, "tastybites_orders_filtered.csv", index=False)
