"""Boxify sidebar, filter bar and report-level filter callbacks (ids prefixed bx-)."""
from dash import html, dcc, callback, Input, Output, State, ALL, ctx, no_update
from Boxify.data import SUB_TYPES, LOCATIONS, MIN_DATE, MAX_DATE, DIM_LABELS, MONTH_DIMS
from common.ui import filter_bar_children, toggle_click, remove_chip, nav_links

FILTERS = [Input("bx-dates", "start_date"), Input("bx-dates", "end_date"),
           Input("bx-subs", "value"), Input("bx-locs", "value"), Input("bxf", "data")]


def sidebar():
    return html.Aside(id="bx-side", className="sidebar", children=[
        html.Div(className="brand", children=[
            html.Div("BX", className="brand-logo"),
            html.Div([html.Div("Boxify", className="brand-name"),
                      html.Div("Customer churn analysis", className="brand-sub")]),
        ]),
        html.Div("Dashboards", className="side-heading"),
        html.Nav(nav_links("Boxify.pages"), className="nav"),
        html.Div("Filters", className="side-heading"),
        html.Div(className="filters", children=[
            html.Label("Joined between"),
            dcc.DatePickerRange(id="bx-dates", min_date_allowed=MIN_DATE, max_date_allowed=MAX_DATE,
                                start_date=MIN_DATE, end_date=MAX_DATE, display_format="DD MMM YYYY"),
            html.Label("Subscription plan"),
            dcc.Dropdown(id="bx-subs", options=SUB_TYPES, multi=True, placeholder="All plans"),
            html.Label("Location"),
            dcc.Dropdown(id="bx-locs", options=LOCATIONS, multi=True, placeholder="All locations"),
            html.Button("↺ Reset all filters", id="bx-reset-side", className="neon-btn reset-btn"),
        ]),
        html.Div("Tip: click any bar, point or slice to filter every page.", className="side-foot"),
        html.Div("Data: Dec 2023 – Nov 2026 · 12,000 subscribers", className="side-foot"),
    ])


def bar():
    return html.Div(id="bx-bar", className="xf-bar")


stores = [dcc.Store(id="bxf", storage_type="session", data={})]


@callback(
    Output("bxf", "data"), Output("bx-dates", "start_date"), Output("bx-dates", "end_date"),
    Output("bx-subs", "value"), Output("bx-locs", "value"),
    Input({"type": "bxf", "idx": ALL, "spec": ALL}, "clickData"),
    Input("bx-reset-side", "n_clicks"), Input("bx-reset-bar", "n_clicks"),
    Input({"type": "bxf-chip", "dim": ALL, "val": ALL}, "n_clicks"),
    State("bxf", "data"), prevent_initial_call=True,
)
def update_filters(_clicks, _r1, _r2, _chips, xf):
    tid = ctx.triggered_id
    keep = (no_update,) * 4
    val = ctx.triggered[0]["value"] if ctx.triggered else None
    if tid in ("bx-reset-side", "bx-reset-bar"):
        return ({}, MIN_DATE, MAX_DATE, None, None) if val else (no_update,) + keep
    if not isinstance(tid, dict) or not val:
        return (no_update,) + keep
    if tid.get("type") == "bxf-chip":
        return (remove_chip(xf, tid["dim"], tid["val"]),) + keep
    if not val.get("points"):
        return (no_update,) + keep
    return (toggle_click(xf, tid["spec"], val["points"][0]),) + keep


@callback(Output("bx-bar", "children"), Input("bxf", "data"), Input("bx-subs", "value"), Input("bx-locs", "value"),
          Input("bx-dates", "start_date"), Input("bx-dates", "end_date"))
def filter_bar(xf, subs, locs, start, end):
    side = []
    if str(start)[:10] != str(MIN_DATE) or str(end)[:10] != str(MAX_DATE):
        side.append(f"Joined {str(start)[:10]} → {str(end)[:10]}")
    if subs:
        side.append("Plan: " + ", ".join(subs))
    if locs:
        side.append("Location: " + ", ".join(locs))
    return filter_bar_children(xf, DIM_LABELS, side, "bx-reset-bar", "bxf-chip", MONTH_DIMS)
