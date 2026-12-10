"""GlowUp sidebar, filter bar and report-level filter callbacks (ids prefixed gu-)."""
from dash import html, dcc, callback, Input, Output, State, ALL, ctx, no_update
from GlowUp.data import CHANNELS, PRODUCTS, MIN_DATE, MAX_DATE, DIM_LABELS
from common.ui import filter_bar_children, toggle_click, remove_chip, nav_links

FILTERS = [Input("gu-dates", "start_date"), Input("gu-dates", "end_date"),
           Input("gu-chans", "value"), Input("gu-prods", "value"), Input("guf", "data")]


def sidebar():
    return html.Aside(id="gu-side", className="sidebar", children=[
        html.Div(className="brand", children=[
            html.Div("GU", className="brand-logo"),
            html.Div([html.Div("GlowUp", className="brand-name"),
                      html.Div("Marketing campaign ROI", className="brand-sub")]),
        ]),
        html.Div("Dashboards", className="side-heading"),
        html.Nav(nav_links("GlowUp.pages"), className="nav"),
        html.Div("Filters", className="side-heading"),
        html.Div(className="filters", children=[
            html.Label("Campaign start date"),
            dcc.DatePickerRange(id="gu-dates", min_date_allowed=MIN_DATE, max_date_allowed=MAX_DATE,
                                start_date=MIN_DATE, end_date=MAX_DATE, display_format="DD MMM YYYY"),
            html.Label("Channel"),
            dcc.Dropdown(id="gu-chans", options=CHANNELS, multi=True, placeholder="All channels"),
            html.Label("Product"),
            dcc.Dropdown(id="gu-prods", options=PRODUCTS, multi=True, placeholder="All products"),
            html.Button("↺ Reset all filters", id="gu-reset-side", className="neon-btn reset-btn"),
        ]),
        html.Div("Tip: click any bar, point or slice to filter every page.", className="side-foot"),
        html.Div("Data: Dec 2025 – Nov 2026 · 127 campaigns", className="side-foot"),
    ])


def bar():
    return html.Div(id="gu-bar", className="xf-bar")


stores = [dcc.Store(id="guf", storage_type="session", data={})]


@callback(
    Output("guf", "data"), Output("gu-dates", "start_date"), Output("gu-dates", "end_date"),
    Output("gu-chans", "value"), Output("gu-prods", "value"),
    Input({"type": "guf", "idx": ALL, "spec": ALL}, "clickData"),
    Input("gu-reset-side", "n_clicks"), Input("gu-reset-bar", "n_clicks"),
    Input({"type": "guf-chip", "dim": ALL, "val": ALL}, "n_clicks"),
    State("guf", "data"), prevent_initial_call=True,
)
def update_filters(_clicks, _r1, _r2, _chips, xf):
    tid = ctx.triggered_id
    keep = (no_update,) * 4
    val = ctx.triggered[0]["value"] if ctx.triggered else None
    if tid in ("gu-reset-side", "gu-reset-bar"):
        return ({}, MIN_DATE, MAX_DATE, None, None) if val else (no_update,) + keep
    if not isinstance(tid, dict) or not val:
        return (no_update,) + keep
    if tid.get("type") == "guf-chip":
        return (remove_chip(xf, tid["dim"], tid["val"]),) + keep
    if not val.get("points"):
        return (no_update,) + keep
    return (toggle_click(xf, tid["spec"], val["points"][0]),) + keep


@callback(Output("gu-bar", "children"), Input("guf", "data"), Input("gu-chans", "value"), Input("gu-prods", "value"),
          Input("gu-dates", "start_date"), Input("gu-dates", "end_date"))
def filter_bar(xf, chans, prods, start, end):
    side = []
    if str(start)[:10] != str(MIN_DATE) or str(end)[:10] != str(MAX_DATE):
        side.append(f"Dates {str(start)[:10]} → {str(end)[:10]}")
    if chans:
        side.append("Channel: " + ", ".join(chans))
    if prods:
        side.append("Products: " + ", ".join(prods))
    return filter_bar_children(xf, DIM_LABELS, side, "gu-reset-bar", "guf-chip", ("Month",))
