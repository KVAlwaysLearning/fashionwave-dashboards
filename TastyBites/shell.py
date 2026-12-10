"""TastyBites sidebar, filter bar and report-level filter callbacks (ids prefixed tb-)."""
from dash import html, dcc, callback, Input, Output, State, ALL, ctx, no_update
from TastyBites.data import CATEGORIES, PRODUCTS, MIN_DATE, MAX_DATE, DIM_LABELS
from common.ui import filter_bar_children, toggle_click, remove_chip, nav_links

FILTERS = [Input("tb-dates", "start_date"), Input("tb-dates", "end_date"),
           Input("tb-cats", "value"), Input("tb-prods", "value"), Input("tbf", "data")]


def sidebar():
    return html.Aside(id="tb-side", className="sidebar", children=[
        html.Div(className="brand", children=[
            html.Div("TB", className="brand-logo"),
            html.Div([html.Div("TastyBites", className="brand-name"),
                      html.Div("Pricing & profitability", className="brand-sub")]),
        ]),
        html.Div("Dashboards", className="side-heading"),
        html.Nav(nav_links("TastyBites.pages"), className="nav"),
        html.Div("Filters", className="side-heading"),
        html.Div(className="filters", children=[
            html.Label("Order date"),
            dcc.DatePickerRange(id="tb-dates", min_date_allowed=MIN_DATE, max_date_allowed=MAX_DATE,
                                start_date=MIN_DATE, end_date=MAX_DATE, display_format="DD MMM YYYY"),
            html.Label("Category"),
            dcc.Dropdown(id="tb-cats", options=CATEGORIES, multi=True, placeholder="All categories"),
            html.Label("Product"),
            dcc.Dropdown(id="tb-prods", options=PRODUCTS, multi=True, placeholder="All products"),
            html.Button("↺ Reset all filters", id="tb-reset-side", className="neon-btn reset-btn"),
        ]),
        html.Div("Tip: click any bar, point or slice to filter every page.", className="side-foot"),
        html.Div("Data: Dec 2024 – Nov 2026 · 30 menu items", className="side-foot"),
    ])


def bar():
    return html.Div(id="tb-bar", className="xf-bar")


stores = [dcc.Store(id="tbf", storage_type="session", data={})]


@callback(
    Output("tbf", "data"), Output("tb-dates", "start_date"), Output("tb-dates", "end_date"),
    Output("tb-cats", "value"), Output("tb-prods", "value"),
    Input({"type": "tbf", "idx": ALL, "spec": ALL}, "clickData"),
    Input("tb-reset-side", "n_clicks"), Input("tb-reset-bar", "n_clicks"),
    Input({"type": "tbf-chip", "dim": ALL, "val": ALL}, "n_clicks"),
    State("tbf", "data"), prevent_initial_call=True,
)
def update_filters(_clicks, _r1, _r2, _chips, xf):
    tid = ctx.triggered_id
    keep = (no_update,) * 4
    val = ctx.triggered[0]["value"] if ctx.triggered else None
    if tid in ("tb-reset-side", "tb-reset-bar"):
        return ({}, MIN_DATE, MAX_DATE, None, None) if val else (no_update,) + keep
    if not isinstance(tid, dict) or not val:
        return (no_update,) + keep
    if tid.get("type") == "tbf-chip":
        return (remove_chip(xf, tid["dim"], tid["val"]),) + keep
    if not val.get("points"):
        return (no_update,) + keep
    return (toggle_click(xf, tid["spec"], val["points"][0]),) + keep


@callback(Output("tb-bar", "children"), Input("tbf", "data"), Input("tb-cats", "value"), Input("tb-prods", "value"),
          Input("tb-dates", "start_date"), Input("tb-dates", "end_date"))
def filter_bar(xf, cats, prods, start, end):
    side = []
    if str(start)[:10] != str(MIN_DATE) or str(end)[:10] != str(MAX_DATE):
        side.append(f"Dates {str(start)[:10]} → {str(end)[:10]}")
    if cats:
        side.append("Category: " + ", ".join(cats))
    if prods:
        side.append("Products: " + ", ".join(prods))
    return filter_bar_children(xf, DIM_LABELS, side, "tb-reset-bar", "tbf-chip", ("Month",))
