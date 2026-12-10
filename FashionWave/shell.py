"""FashionWave sidebar, filter bar and report-level filter callbacks."""
from dash import html, dcc, callback, Input, Output, State, ALL, ctx, no_update
from FashionWave.data import STORES, CATEGORIES, MIN_DATE, MAX_DATE, DIM_LABELS
from common.ui import filter_bar_children, toggle_click, remove_chip, nav_links

KEY = "fashionwave"
PREFIX = "/fashionwave"


def sidebar():
    return html.Aside(id="fw-side", className="sidebar", children=[
        html.Div(className="brand", children=[
            html.Div("FW", className="brand-logo"),
            html.Div([html.Div("FashionWave", className="brand-name"),
                      html.Div("Retail sales analysis", className="brand-sub")]),
        ]),
        html.Div("Dashboards", className="side-heading"),
        html.Nav(nav_links("FashionWave.pages"), className="nav"),
        html.Div("Filters", className="side-heading"),
        html.Div(className="filters", children=[
            html.Label("Date range"),
            dcc.DatePickerRange(id="f-dates", min_date_allowed=MIN_DATE, max_date_allowed=MAX_DATE,
                                start_date=MIN_DATE, end_date=MAX_DATE, display_format="DD MMM YYYY"),
            html.Label("Store"),
            dcc.Dropdown(id="f-stores", options=STORES, multi=True, placeholder="All stores"),
            html.Label("Category"),
            dcc.Dropdown(id="f-cats", options=CATEGORIES, multi=True, placeholder="All categories"),
            html.Button("↺ Reset all filters", id="reset-side", className="neon-btn reset-btn"),
        ]),
        html.Div("Tip: click any bar, point or slice to filter every page.", className="side-foot"),
        html.Div("Data: Dec 2024 – Nov 2026 · 50 stores", className="side-foot"),
    ])


def bar():
    return html.Div(id="xf-bar", className="xf-bar")


stores = [dcc.Store(id="xf", storage_type="session", data={})]


@callback(
    Output("xf", "data"), Output("f-dates", "start_date"), Output("f-dates", "end_date"),
    Output("f-stores", "value"), Output("f-cats", "value"),
    Input({"type": "xf", "idx": ALL, "spec": ALL}, "clickData"),
    Input("reset-side", "n_clicks"), Input("reset-bar", "n_clicks"),
    Input({"type": "xf-chip", "dim": ALL, "val": ALL}, "n_clicks"),
    State("xf", "data"), prevent_initial_call=True,
)
def update_filters(_clicks, _r1, _r2, _chips, xf):
    tid = ctx.triggered_id
    keep = (no_update,) * 4
    val = ctx.triggered[0]["value"] if ctx.triggered else None
    if tid in ("reset-side", "reset-bar"):
        return ({}, MIN_DATE, MAX_DATE, None, None) if val else (no_update,) + keep
    if not isinstance(tid, dict) or not val:
        return (no_update,) + keep
    if tid.get("type") == "xf-chip":
        return (remove_chip(xf, tid["dim"], tid["val"]),) + keep
    if not val.get("points"):
        return (no_update,) + keep
    return (toggle_click(xf, tid["spec"], val["points"][0]),) + keep


@callback(Output("xf-bar", "children"), Input("xf", "data"),
          Input("f-stores", "value"), Input("f-cats", "value"),
          Input("f-dates", "start_date"), Input("f-dates", "end_date"))
def filter_bar(xf, stores_sel, cats, start, end):
    side = []
    if str(start)[:10] != str(MIN_DATE) or str(end)[:10] != str(MAX_DATE):
        side.append(f"Dates {str(start)[:10]} → {str(end)[:10]}")
    if stores_sel:
        side.append("Stores: " + ", ".join(stores_sel))
    if cats:
        side.append("Category: " + ", ".join(cats))
    return filter_bar_children(xf, DIM_LABELS, side, "reset-bar", "xf-chip")
