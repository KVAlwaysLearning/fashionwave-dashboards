"""ToyJoy sidebar, filter bar and report-level filter callbacks (ids prefixed tj-)."""
from dash import html, dcc, callback, Input, Output, State, ALL, ctx, no_update
from ToyJoy.data import CATEGORIES, STORES, MIN_DATE, MAX_DATE, DIM_LABELS
from common.ui import filter_bar_children, toggle_click, remove_chip, nav_links

FILTERS = [Input("tj-dates", "start_date"), Input("tj-dates", "end_date"),
           Input("tj-cats", "value"), Input("tj-stores", "value"), Input("tjf", "data")]


def sidebar():
    return html.Aside(id="tj-side", className="sidebar", children=[
        html.Div(className="brand", children=[
            html.Div("TJ", className="brand-logo"),
            html.Div([html.Div("ToyJoy", className="brand-name"),
                      html.Div("Seasonal inventory", className="brand-sub")]),
        ]),
        html.Div("Dashboards", className="side-heading"),
        html.Nav(nav_links("ToyJoy.pages"), className="nav"),
        html.Div("Filters", className="side-heading"),
        html.Div(className="filters", children=[
            html.Label("Week"),
            dcc.DatePickerRange(id="tj-dates", min_date_allowed=MIN_DATE, max_date_allowed=MAX_DATE,
                                start_date=MIN_DATE, end_date=MAX_DATE, display_format="DD MMM YYYY"),
            html.Label("Category"),
            dcc.Dropdown(id="tj-cats", options=CATEGORIES, multi=True, placeholder="All categories"),
            html.Label("Store"),
            dcc.Dropdown(id="tj-stores", options=STORES, multi=True, placeholder="All stores"),
            html.Button("↺ Reset all filters", id="tj-reset-side", className="neon-btn reset-btn"),
        ]),
        html.Div("Tip: click any bar, point or slice to filter every page.", className="side-foot"),
        html.Div("Data: Dec 2023 – Nov 2026 · 32 toys · 6 stores", className="side-foot"),
    ])


def bar():
    return html.Div(id="tj-bar", className="xf-bar")


stores = [dcc.Store(id="tjf", storage_type="session", data={})]


@callback(
    Output("tjf", "data"), Output("tj-dates", "start_date"), Output("tj-dates", "end_date"),
    Output("tj-cats", "value"), Output("tj-stores", "value"),
    Input({"type": "tjf", "idx": ALL, "spec": ALL}, "clickData"),
    Input("tj-reset-side", "n_clicks"), Input("tj-reset-bar", "n_clicks"),
    Input({"type": "tjf-chip", "dim": ALL, "val": ALL}, "n_clicks"),
    State("tjf", "data"), prevent_initial_call=True,
)
def update_filters(_clicks, _r1, _r2, _chips, xf):
    tid = ctx.triggered_id
    keep = (no_update,) * 4
    val = ctx.triggered[0]["value"] if ctx.triggered else None
    if tid in ("tj-reset-side", "tj-reset-bar"):
        return ({}, MIN_DATE, MAX_DATE, None, None) if val else (no_update,) + keep
    if not isinstance(tid, dict) or not val:
        return (no_update,) + keep
    if tid.get("type") == "tjf-chip":
        return (remove_chip(xf, tid["dim"], tid["val"]),) + keep
    if not val.get("points"):
        return (no_update,) + keep
    return (toggle_click(xf, tid["spec"], val["points"][0]),) + keep


@callback(Output("tj-bar", "children"), Input("tjf", "data"), Input("tj-cats", "value"), Input("tj-stores", "value"),
          Input("tj-dates", "start_date"), Input("tj-dates", "end_date"))
def filter_bar(xf, cats, stores, start, end):
    side = []
    if str(start)[:10] != str(MIN_DATE) or str(end)[:10] != str(MAX_DATE):
        side.append(f"Dates {str(start)[:10]} → {str(end)[:10]}")
    if cats:
        side.append("Category: " + ", ".join(cats))
    if stores:
        side.append("Stores: " + ", ".join(stores))
    return filter_bar_children(xf, DIM_LABELS, side, "tj-reset-bar", "tjf-chip", ("Month",))
