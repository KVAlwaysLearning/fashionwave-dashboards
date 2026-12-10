import dash
from dash import html, dcc, dash_table, callback, Input, Output, State
from GlowUp.data import DF, QUALITY, filtered, apply_xf
from GlowUp.shell import FILTERS
from common.ui import page_header, kpi, TABLE_CELL, TABLE_HEADER, TABLE_HOVER, insight

dash.register_page(__name__, path="/glowup/dataset", name="Dataset", order=6, icon="☰")

COLUMNS = ["CampaignID", "CampaignName", "StartDate", "EndDate", "Channel", "Spend", "LeadsGenerated", "Conversions",
           "RevenueGenerated", "Clicks", "Impressions", "ROI %", "CPA", "Imputed"]
DICTIONARY = [
    ("CampaignID", "Unique campaign identifier", "String"),
    ("CampaignName", "Name of the campaign: theme | product | format", "String"),
    ("StartDate", "Campaign start date", "DateTime"), ("EndDate", "Campaign end date", "DateTime"),
    ("Channel", "Marketing channel (Social Media, Influencer, Email, Event)", "String"),
    ("Spend", "Amount spent on the campaign (₹)", "Float"),
    ("LeadsGenerated", "Number of leads generated", "Integer"),
    ("Conversions", "Number of leads converted into paying customers", "Integer"),
    ("RevenueGenerated", "Revenue attributed to the campaign (₹)", "Float"),
    ("Clicks", "Number of clicks (digital campaigns)", "Integer"),
    ("Impressions", "Number of impressions (digital campaigns; email = messages delivered)", "Integer"),
    ("ROI %", "Calculated: (Revenue − Spend) ÷ Spend × 100", "Float (derived)"),
    ("CPA", "Calculated: Spend ÷ Conversions", "Float (derived)"),
    ("Imputed", "Clicks or impressions filled in during cleaning", "Boolean (derived)"),
]
MISSING = {"Clicks": f"{QUALITY['events'] + QUALITY['missing_clicks_digital']} ({QUALITY['events']} offline events)",
           "Impressions": f"{QUALITY['events'] + QUALITY['missing_impr_digital']} ({QUALITY['events']} offline events)"}
dict_rows = [{"Column": c, "Description": t, "Data type": ty, "Missing (raw)": MISSING.get(c, 0)} for c, t, ty in DICTIONARY]

layout = html.Div([
    page_header("Dataset", "The cleaned campaign data behind every GlowUp dashboard. Sidebar filters and chart selections apply here too."),
    html.Div(className="kpi-row", children=[
        kpi("Campaigns", f"{QUALITY['clean_rows']:,}"), kpi("Channels", f"{DF['Channel'].nunique()}"),
        kpi("Formats", f"{DF['Format'].nunique()}"), kpi("Period", "Dec 2025 – Nov 2026"),
    ]),
    html.Div(className="card full", children=[
        html.Div(className="toolbar", children=[
            html.H3("Campaigns", style={"margin": 0}),
            html.Div([html.Span(id="gu-ds-count", className="muted"),
                      html.Button("⬇ Download filtered CSV", id="gu-ds-download-btn", className="neon-btn")]),
        ]),
        dash_table.DataTable(id="gu-ds-table", columns=[{"name": c, "id": c} for c in COLUMNS], page_current=0, page_size=15,
                             page_action="custom", sort_action="custom", sort_mode="single", sort_by=[],
                             style_table={"overflowX": "auto"}, style_cell=TABLE_CELL, style_header=TABLE_HEADER,
                             style_data_conditional=TABLE_HOVER + [
                                 {"if": {"filter_query": "{ROI %} < 0", "column_id": "ROI %"}, "color": "#FF8296", "fontWeight": "700"},
                                 {"if": {"filter_query": '{Imputed} = "Yes"'}, "color": "#F5E50A"}]),
        dcc.Download(id="gu-ds-download"),
    ]),
    insight("Loss-making campaigns are shown in red; rows where clicks or impressions were filled in are shown in yellow. "
            "Offline events have no clicks or impressions."),
    html.Div(className="card full", children=[
        html.H3("Data dictionary"),
        dash_table.DataTable(dict_rows, [{"name": c, "id": c} for c in dict_rows[0]], style_cell={**TABLE_CELL, "whiteSpace": "normal"},
                             style_header=TABLE_HEADER, style_data_conditional=TABLE_HOVER),
    ]),
])


def _view(start, end, chans, prods, xf, sort_by=None):
    d = apply_xf(filtered(start, end, chans, prods), xf)
    if sort_by:
        d = d.sort_values(sort_by[0]["column_id"], ascending=sort_by[0]["direction"] == "asc")
    out = d[COLUMNS].copy()
    for c in ["StartDate", "EndDate"]:
        out[c] = out[c].dt.strftime("%Y-%m-%d")
    out[["ROI %", "CPA"]] = out[["ROI %", "CPA"]].round(1)
    out["Imputed"] = out["Imputed"].map({True: "Yes", False: ""})
    return out


@callback(Output("gu-ds-table", "data"), Output("gu-ds-table", "page_count"), Output("gu-ds-count", "children"),
          Input("gu-ds-table", "page_current"), Input("gu-ds-table", "page_size"), Input("gu-ds-table", "sort_by"), *FILTERS)
def page(pc, ps, sort_by, start, end, chans, prods, xf):
    d = _view(start, end, chans, prods, xf, sort_by)
    return d.iloc[pc * ps:(pc + 1) * ps].to_dict("records"), max(1, -(-len(d) // ps)), f"{len(d):,} campaigns match the filters   "


@callback(Output("gu-ds-download", "data"), Input("gu-ds-download-btn", "n_clicks"),
          State("gu-dates", "start_date"), State("gu-dates", "end_date"), State("gu-chans", "value"), State("gu-prods", "value"),
          State("guf", "data"), prevent_initial_call=True)
def download(_, start, end, chans, prods, xf):
    return dcc.send_data_frame(_view(start, end, chans, prods, xf).to_csv, "glowup_campaigns_filtered.csv", index=False)
