"""FashionWave Sales Dashboards: multi-page Dash app (deployed on Render)."""
import dash
from dash import Dash, html, dcc
from data import STORES, CATEGORIES, MIN_DATE, MAX_DATE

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
        ]),
        html.Div("Data: Dec 2024 – Nov 2026 · 50 stores", className="side-foot"),
    ])


app.layout = html.Div(className="shell", children=[
    dcc.Location(id="url"),
    sidebar(),
    html.Main(dash.page_container, className="content"),
])

# Highlight the active page in the sidebar
app.clientside_callback(
    """function(path){
        const out = [];
        document.querySelectorAll('.nav-link').forEach(a=>{
            a.classList.toggle('active', a.getAttribute('href')===path);
        });
        return window.dash_clientside.no_update;
    }""",
    dash.Output("url", "hash"), dash.Input("url", "pathname"),
)

if __name__ == "__main__":
    app.run(debug=True)
