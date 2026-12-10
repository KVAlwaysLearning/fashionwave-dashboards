"""FashionWave Sales Dashboards: multi-page Dash app (deployed on Render)."""
import dash
from dash import Dash, html, dcc, Input, Output, State, ALL, ctx, no_update
from data import STORES, CATEGORIES, MIN_DATE, MAX_DATE, DIM_LABELS
from components import parse_spec, norm

app = Dash(__name__, use_pages=True, suppress_callback_exceptions=True,
           title="FashionWave Dashboards")
server = app.server  # used by gunicorn on Render


def sidebar():
    links = [
        dcc.Link(html.Div([html.Span(p["icon"], className="nav-icon"), p["name"]]),
                 href=p["relative_path"], className="nav-link", id=f"nav-{p['module']}")
        for p in sorted(dash.page_registry.values(), key=lambda p: p["order"])
    ]
    return html.Aside(className="sidebar", children=[
        html.Div(className="brand", children=[
            html.Div("FW", className="brand-logo"),
            html.Div([html.Div("FashionWave", className="brand-name"),
                      html.Div("Sales analytics", className="brand-sub")]),
        ]),
        html.Div("Dashboards", className="side-heading"),
        html.Nav(links, className="nav"),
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


app.layout = html.Div(className="shell", children=[
    dcc.Location(id="url"),
    dcc.Store(id="xf", storage_type="session", data={}),
    sidebar(),
    html.Main(className="content", children=[
        html.Div(id="xf-bar", className="xf-bar"),
        dash.page_container,
    ]),
])


# ---- report-level filtering: chart clicks + reset ----
@app.callback(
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
    if tid in ("reset-side", "reset-bar"):
        if not ctx.triggered[0]["value"]:
            return (no_update,) + keep
        return {}, MIN_DATE, MAX_DATE, None, None
    if not isinstance(tid, dict):
        return (no_update,) + keep
    xf = {k: list(v) for k, v in (xf or {}).items()}
    if tid.get("type") == "xf-chip":           # remove one filter chip
        if not ctx.triggered[0]["value"]:
            return (no_update,) + keep
        vals = [v for v in xf.get(tid["dim"], []) if v != tid["val"]]
        if vals:
            xf[tid["dim"]] = vals
        else:
            xf.pop(tid["dim"], None)
        return (xf,) + keep
    click = ctx.triggered[0]["value"]
    if not click or not click.get("points"):
        return (no_update,) + keep
    pt = click["points"][0]
    for dim, src in parse_spec(tid["spec"]):
        if src in ("x", "y", "label"):
            v = pt.get(src)
        else:
            cd = pt.get("customdata")
            i = int(src[1:])
            v = cd[i] if isinstance(cd, list) else cd
        if v is None:
            continue
        v = norm(dim, v)
        vals = xf.get(dim, [])
        vals = [x for x in vals if x != v] if v in vals else vals + [v]   # toggle
        if vals:
            xf[dim] = vals
        else:
            xf.pop(dim, None)
    return (xf,) + keep


@app.callback(Output("xf-bar", "children"), Input("xf", "data"),
              Input("f-stores", "value"), Input("f-cats", "value"),
              Input("f-dates", "start_date"), Input("f-dates", "end_date"))
def filter_bar(xf, stores, cats, start, end):
    chips = []
    for dim, vals in (xf or {}).items():
        for v in vals:
            label = v
            if dim == "Month":
                import pandas as pd
                label = pd.Timestamp(v).strftime("%b %Y")
            chips.append(html.Button([f"{DIM_LABELS.get(dim, dim)}: {label}", html.Span(" ✕", className="chip-x")],
                                     id={"type": "xf-chip", "dim": dim, "val": v}, className="chip"))
    side = []
    if str(start)[:10] != str(MIN_DATE) or str(end)[:10] != str(MAX_DATE):
        side.append(f"Dates {str(start)[:10]} → {str(end)[:10]}")
    if stores:
        side.append("Stores: " + ", ".join(stores))
    if cats:
        side.append("Category: " + ", ".join(cats))
    active = bool(chips or side)
    return [
        html.Span("Active filters" if active else "No filters applied: click any chart element to filter all pages",
                  className="xf-title"),
        *chips,
        *[html.Span(s, className="chip chip-side") for s in side],
        html.Button("↺ Reset all", id="reset-bar", className="neon-btn reset-btn small",
                    style={} if active else {"display": "none"}),
    ]


# Highlight the active page in the sidebar
app.clientside_callback(
    """function(path){
        document.querySelectorAll('.nav-link').forEach(a=>{
            a.classList.toggle('active', a.getAttribute('href')===path);
        });
        return window.dash_clientside.no_update;
    }""",
    Output("url", "hash"), Input("url", "pathname"),
)

if __name__ == "__main__":
    app.run(debug=True)
