import dash
from dash import html, dcc, dash_table, callback, Input, Output, State
import pandas as pd
from FashionWave.data import DF, QUALITY, filtered, apply_xf
from FashionWave.components import page_header, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER, insight

dash.register_page(__name__, path="/fashionwave/dataset", name="Dataset", order=6, icon="☰")

COLUMNS = ["InvoiceNo", "Date", "StoreID", "ProductID", "Category", "Quantity", "UnitPrice",
           "Discount", "CostPerUnit", "CustomerType", "PaymentMode", "Revenue", "Profit"]
DICTIONARY = [
    ("InvoiceNo", "Unique transaction ID", "String"),
    ("Date", "Transaction date and time", "DateTime"),
    ("StoreID", "Store identifier (S01–S50)", "String"),
    ("ProductID", "Unique product code", "String"),
    ("Category", "Product category (Clothing, Accessories, Shoes)", "String"),
    ("Quantity", "Number of units sold", "Integer"),
    ("UnitPrice", "Price per unit (₹)", "Float"),
    ("Discount", "Discount applied (%)", "Float"),
    ("CostPerUnit", "Cost of the product per unit (₹)", "Float"),
    ("CustomerType", "New / Returning customer", "String"),
    ("PaymentMode", "Cash / Card / Digital", "String"),
    ("Revenue", "Calculated: Quantity × UnitPrice × (1 − Discount/100)", "Float (derived)"),
    ("Profit", "Calculated: Revenue − Quantity × CostPerUnit", "Float (derived)"),
]
MISSING = {"Discount": QUALITY["missing_discount"], "CustomerType": QUALITY["missing_customer"]}
dict_rows = [{"Column": c, "Description": d, "Data type": t, "Missing (raw)": MISSING.get(c, 0)} for c, d, t in DICTIONARY]
PAGE_SIZE = 15

layout = html.Div([
    page_header("Dataset", "The cleaned transaction data behind every dashboard. Sidebar filters and chart selections apply here too."),
    html.Div(className="kpi-row", children=[
        kpi("Rows", f"{QUALITY['clean_rows']:,}"),
        kpi("Columns", "11 + 2 derived"),
        kpi("Period", "Dec 2024 – Nov 2026"),
        kpi("Stores · products", f"{DF['StoreID'].nunique()} · {DF['ProductID'].nunique()}"),
    ]),
    html.Div(className="card full", children=[
        html.Div(className="toolbar", children=[
            html.H3("Transactions", style={"margin": 0}),
            html.Div([html.Span(id="ds-count", className="muted"),
                      html.Button("⬇ Download filtered CSV", id="ds-download-btn", className="neon-btn")]),
        ]),
        dash_table.DataTable(
            id="ds-table", columns=[{"name": c, "id": c} for c in COLUMNS],
            page_current=0, page_size=PAGE_SIZE, page_action="custom",
            sort_action="custom", sort_mode="single", sort_by=[],
            style_table={"overflowX": "auto"}, style_cell=TABLE_CELL, style_header=TABLE_HEADER,
            style_data_conditional=TABLE_HOVER + [
                {"if": {"filter_query": "{Discount} > 30", "column_id": "Discount"}, "color": "#FF8296", "fontWeight": "700"},
            ],
        ),
        dcc.Download(id="ds-download"),
    ]),
    insight("Discounts above 30% are shown in red: they break company policy and are flagged in the analysis."),
    html.Div(className="card full", children=[
        html.H3("Data dictionary"),
        dash_table.DataTable(dict_rows, [{"name": c, "id": c} for c in dict_rows[0]],
                             style_cell={**TABLE_CELL, "whiteSpace": "normal"}, style_header=TABLE_HEADER,
                             style_data_conditional=TABLE_HOVER),
    ]),
])


def _view(start, end, stores, cats, sort_by, xf=None):
    d = apply_xf(filtered(start, end, stores, cats), xf)
    if sort_by:
        d = d.sort_values(sort_by[0]["column_id"], ascending=sort_by[0]["direction"] == "asc")
    return d


@callback(Output("ds-table", "data"), Output("ds-table", "page_count"), Output("ds-count", "children"),
          Input("ds-table", "page_current"), Input("ds-table", "page_size"), Input("ds-table", "sort_by"),
          Input("f-dates", "start_date"), Input("f-dates", "end_date"), Input("f-stores", "value"), Input("f-cats", "value"),
          Input("xf", "data"))
def page(page_current, page_size, sort_by, start, end, stores, cats, xf):
    d = _view(start, end, stores, cats, sort_by, xf)
    chunk = d.iloc[page_current * page_size:(page_current + 1) * page_size][COLUMNS].copy()
    chunk["Date"] = chunk["Date"].dt.strftime("%Y-%m-%d %H:%M")
    chunk[["Revenue", "Profit"]] = chunk[["Revenue", "Profit"]].round(2)
    pages = max(1, -(-len(d) // page_size))
    return chunk.to_dict("records"), pages, f"{len(d):,} rows match the filters   "


@callback(Output("ds-download", "data"), Input("ds-download-btn", "n_clicks"),
          State("f-dates", "start_date"), State("f-dates", "end_date"), State("f-stores", "value"), State("f-cats", "value"),
          State("xf", "data"), prevent_initial_call=True)
def download(_, start, end, stores, cats, xf):
    d = apply_xf(filtered(start, end, stores, cats), xf)[COLUMNS].copy()
    d[["Revenue", "Profit"]] = d[["Revenue", "Profit"]].round(2)
    return dcc.send_data_frame(d.to_csv, "fashionwave_sales_filtered.csv", index=False)
