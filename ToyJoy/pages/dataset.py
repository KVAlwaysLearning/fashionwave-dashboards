import dash
from dash import html, dcc, dash_table, callback, Input, Output, State
from ToyJoy.data import DF, QUALITY, filtered, apply_xf
from ToyJoy.shell import FILTERS
from common.ui import page_header, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER, insight

dash.register_page(__name__, path="/toyjoy/dataset", name="Dataset", order=7, icon="☰")

COLUMNS = ["ProductID", "ProductName", "Category", "StoreID", "Date", "UnitsSold", "UnitsInStock", "UnitCost", "UnitPrice", "Season",
           "Revenue", "LostUnits", "StockImputed"]
DICTIONARY = [
    ("ProductID", "Unique product code (listed twice in the brief; one column in the data)", "String"),
    ("ProductName", "Name of the product", "String"),
    ("Category", "Action Figures, Puzzles, Dolls, Board Games (cleaned)", "String"),
    ("StoreID", "Store identifier (5 retail stores + online warehouse)", "String"),
    ("Date", "Week ending (Sunday)", "DateTime"), ("UnitsSold", "Units sold in the week", "Integer"),
    ("UnitsInStock", "Stock at the end of the week", "Integer"), ("UnitCost", "Cost per unit (₹)", "Float"),
    ("UnitPrice", "Selling price per unit (₹)", "Float"),
    ("Season", "Diwali, Christmas & New Year, Children's Day, Summer Holidays, Back to School, Regular", "String"),
    ("Revenue", "Calculated: UnitsSold × UnitPrice", "Float (derived)"),
    ("LostUnits", "Estimated sales lost in stockout weeks", "Float (derived)"),
    ("StockImputed", "Stock count was blank and filled in", "Boolean (derived)"),
]
MISSING = {"UnitsInStock": QUALITY["missing_stock"], "Category": f"{QUALITY['bad_category']} inconsistent labels"}
dict_rows = [{"Column": c, "Description": t, "Data type": ty, "Issues (raw)": MISSING.get(c, 0)} for c, t, ty in DICTIONARY]

layout = html.Div([
    page_header("Dataset", "The cleaned weekly product-store records behind every ToyJoy dashboard. Sidebar filters and chart selections apply here too."),
    html.Div(className="kpi-row", children=[
        kpi("Rows", f"{QUALITY['clean_rows']:,}"), kpi("Products", f"{DF['ProductID'].nunique()}"),
        kpi("Stores", f"{DF['StoreID'].nunique()}"), kpi("Period", "Dec 2023 – Nov 2026 (157 weeks)"),
    ]),
    html.Div(className="card full", children=[
        html.Div(className="toolbar", children=[
            html.H3("Weekly records", style={"margin": 0}),
            html.Div([html.Span(id="tj-ds-count", className="muted"),
                      html.Button("⬇ Download filtered CSV", id="tj-ds-download-btn", className="neon-btn")]),
        ]),
        dash_table.DataTable(id="tj-ds-table", columns=[{"name": c, "id": c} for c in COLUMNS], page_current=0, page_size=15,
                             page_action="custom", sort_action="custom", sort_mode="single", sort_by=[],
                             style_table={"overflowX": "auto"}, style_cell=TABLE_CELL, style_header=TABLE_HEADER,
                             style_data_conditional=TABLE_HOVER + [
                                 {"if": {"filter_query": "{UnitsInStock} = 0", "column_id": "UnitsInStock"}, "color": "#FF8296", "fontWeight": "700"},
                                 {"if": {"filter_query": '{StockImputed} = "Yes"'}, "color": "#F5E50A"}]),
        dcc.Download(id="tj-ds-download"),
    ]),
    insight("Weeks that ended with zero stock are shown in red; rows where the stock count was blank and filled in are shown in yellow."),
    html.Div(className="card full", children=[
        html.H3("Data dictionary"),
        dash_table.DataTable(dict_rows, [{"name": c, "id": c} for c in dict_rows[0]], style_cell={**TABLE_CELL, "whiteSpace": "normal"},
                             style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
    ]),
])


def _view(start, end, cats, stores, xf, sort_by=None):
    d = apply_xf(filtered(start, end, cats, stores), xf)
    if sort_by:
        d = d.sort_values(sort_by[0]["column_id"], ascending=sort_by[0]["direction"] == "asc")
    else:
        d = d.sort_values(["Date", "StoreID", "ProductID"], ascending=[False, True, True])
    out = d[COLUMNS].copy()
    out["Date"] = out["Date"].dt.strftime("%Y-%m-%d")
    out["StockImputed"] = out["StockImputed"].map({True: "Yes", False: ""})
    return out


@callback(Output("tj-ds-table", "data"), Output("tj-ds-table", "page_count"), Output("tj-ds-count", "children"),
          Input("tj-ds-table", "page_current"), Input("tj-ds-table", "page_size"), Input("tj-ds-table", "sort_by"), *FILTERS)
def page(pc, ps, sort_by, start, end, cats, stores, xf):
    d = _view(start, end, cats, stores, xf, sort_by)
    return d.iloc[pc * ps:(pc + 1) * ps].to_dict("records"), max(1, -(-len(d) // ps)), f"{len(d):,} rows match the filters   "


@callback(Output("tj-ds-download", "data"), Input("tj-ds-download-btn", "n_clicks"),
          State("tj-dates", "start_date"), State("tj-dates", "end_date"), State("tj-cats", "value"), State("tj-stores", "value"),
          State("tjf", "data"), prevent_initial_call=True)
def download(_, start, end, cats, stores, xf):
    return dcc.send_data_frame(_view(start, end, cats, stores, xf).to_csv, "toyjoy_inventory_filtered.csv", index=False)
