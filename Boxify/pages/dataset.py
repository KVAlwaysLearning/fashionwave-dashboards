import dash
from dash import html, dcc, dash_table, callback, Input, Output, State
from Boxify.data import DF, QUALITY, filtered, apply_xf
from Boxify.shell import FILTERS
from common.ui import page_header, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER, insight

dash.register_page(__name__, path="/boxify/dataset", name="Dataset", order=6, icon="☰")

RAW = ["CustomerID", "JoinDate", "CancelDate", "Age", "Gender", "Location", "SubscriptionType", "TotalSpent",
       "BoxesReceived", "EngagementScore", "PaymentMode"]
DERIVED = ["Status", "TenureMonths", "AgeGroup", "EngagementBand", "RiskScore"]
COLUMNS = RAW + DERIVED
DICTIONARY = [
    ("CustomerID", "Unique customer identifier", "String"), ("JoinDate", "Subscription start date", "DateTime"),
    ("CancelDate", "Cancellation date (blank if active)", "DateTime / blank"), ("Age", "Age of the customer", "Integer"),
    ("Gender", "Male / Female / Other", "String"), ("Location", "City", "String"),
    ("SubscriptionType", "Monthly / Quarterly / Annual", "String"), ("TotalSpent", "Total amount paid so far (₹)", "Float"),
    ("BoxesReceived", "Number of boxes delivered", "Integer"), ("EngagementScore", "Activity metric (0–100)", "Integer"),
    ("PaymentMode", "Card / UPI / PayPal / Other", "String"),
    ("Status", "Derived: Active or Churned", "String (derived)"),
    ("TenureMonths", "Derived: months from join to cancel (or 30 Nov 2026)", "Float (derived)"),
    ("AgeGroup", "Derived: 18–24, 25–34, 35–44, 45–54, 55+", "String (derived)"),
    ("EngagementBand", "Derived: Very low … Very high (20-point bands)", "String (derived)"),
    ("RiskScore", "Model: predicted chance of cancelling within 6 months", "Float (model)"),
]
MISSING = {"Age": QUALITY["missing_age"], "Location": QUALITY["missing_location"]}
dict_rows = [{"Column": c, "Description": t, "Data type": ty, "Missing (raw)": MISSING.get(c, 0)} for c, t, ty in DICTIONARY]

layout = html.Div([
    page_header("Dataset", "The cleaned subscriber data behind every Boxify dashboard. Sidebar filters and chart selections apply here too."),
    html.Div(className="kpi-row", children=[
        kpi("Subscribers", f"{QUALITY['clean_rows']:,}"), kpi("Columns", "11 + 5 derived"),
        kpi("Joined", "Dec 2023 – Nov 2026"), kpi("Cities", f"{DF['Location'].nunique()}"),
    ]),
    html.Div(className="card full", children=[
        html.Div(className="toolbar", children=[
            html.H3("Subscribers", style={"margin": 0}),
            html.Div([html.Span(id="bx-ds-count", className="muted"),
                      html.Button("⬇ Download filtered CSV", id="bx-ds-download-btn", className="neon-btn")]),
        ]),
        dash_table.DataTable(id="bx-ds-table", columns=[{"name": c, "id": c} for c in COLUMNS],
                             page_current=0, page_size=15, page_action="custom", sort_action="custom", sort_mode="single",
                             sort_by=[], style_table={"overflowX": "auto"}, style_cell=TABLE_CELL, style_header=TABLE_HEADER,
                             style_data_conditional=TABLE_HOVER + [
                                 {"if": {"filter_query": '{Status} = "Churned"', "column_id": "Status"}, "color": "#FF8296", "fontWeight": "700"}]),
        dcc.Download(id="bx-ds-download"),
    ]),
    insight("Churned subscribers are shown in red. RiskScore comes from the churn model on the Churn prediction page."),
    html.Div(className="card full", children=[
        html.H3("Data dictionary"),
        dash_table.DataTable(dict_rows, [{"name": c, "id": c} for c in dict_rows[0]],
                             style_cell={**TABLE_CELL, "whiteSpace": "normal"}, style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
    ]),
])


def _view(start, end, subs, locs, xf, sort_by=None):
    d = apply_xf(filtered(start, end, subs, locs), xf)
    if sort_by:
        d = d.sort_values(sort_by[0]["column_id"], ascending=sort_by[0]["direction"] == "asc")
    out = d[COLUMNS].copy()
    for c in ("JoinDate", "CancelDate"):
        out[c] = out[c].dt.strftime("%Y-%m-%d").fillna("")
    out["RiskScore"] = out["RiskScore"].round(3)
    out["Age"] = out["Age"].astype("object").where(out["Age"].notna(), "")
    return out


@callback(Output("bx-ds-table", "data"), Output("bx-ds-table", "page_count"), Output("bx-ds-count", "children"),
          Input("bx-ds-table", "page_current"), Input("bx-ds-table", "page_size"), Input("bx-ds-table", "sort_by"), *FILTERS)
def page(pc, ps, sort_by, start, end, subs, locs, xf):
    d = _view(start, end, subs, locs, xf, sort_by)
    return d.iloc[pc * ps:(pc + 1) * ps].to_dict("records"), max(1, -(-len(d) // ps)), f"{len(d):,} subscribers match the filters   "


@callback(Output("bx-ds-download", "data"), Input("bx-ds-download-btn", "n_clicks"),
          State("bx-dates", "start_date"), State("bx-dates", "end_date"), State("bx-subs", "value"), State("bx-locs", "value"),
          State("bxf", "data"), prevent_initial_call=True)
def download(_, start, end, subs, locs, xf):
    return dcc.send_data_frame(_view(start, end, subs, locs, xf).to_csv, "boxify_customers_filtered.csv", index=False)
