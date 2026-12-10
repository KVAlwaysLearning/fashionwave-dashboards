"""Case Studies hub: landing page + one set of dashboards per case study (deployed on Render)."""
import dash
from dash import Dash, html, dcc, Input, Output
from registry import CASE_STUDIES, GITHUB

app = Dash(__name__, use_pages=True, suppress_callback_exceptions=True,
           title="Case Studies · Business & Data Analytics")
server = app.server  # used by gunicorn on Render

# register each case study's pages + callbacks (after the app exists)
import FashionWave.pages.overview, FashionWave.pages.category, FashionWave.pages.weekend  # noqa: E401,F401
import FashionWave.pages.discount, FashionWave.pages.stores, FashionWave.pages.customers  # noqa: E401,F401
import FashionWave.pages.dataset, FashionWave.pages.data_quality  # noqa: E401,F401
import Boxify.pages.overview, Boxify.pages.segments, Boxify.pages.engagement, Boxify.pages.value  # noqa: E401,F401
import Boxify.pages.prediction, Boxify.pages.dataset, Boxify.pages.data_quality  # noqa: E401,F401
import TastyBites.pages.overview, TastyBites.pages.products, TastyBites.pages.volume  # noqa: E401,F401
import TastyBites.pages.discounts, TastyBites.pages.pricing, TastyBites.pages.bundles  # noqa: E401,F401
import TastyBites.pages.dataset, TastyBites.pages.data_quality  # noqa: E401,F401
import GlowUp.pages.overview, GlowUp.pages.campaigns, GlowUp.pages.channels, GlowUp.pages.lead_quality  # noqa: E401,F401
import GlowUp.pages.timing, GlowUp.pages.budget, GlowUp.pages.dataset, GlowUp.pages.data_quality  # noqa: E401,F401
import ToyJoy.pages.overview, ToyJoy.pages.overstock, ToyJoy.pages.stockouts, ToyJoy.pages.seasonality  # noqa: E401,F401
import ToyJoy.pages.forecast, ToyJoy.pages.reorder, ToyJoy.pages.products, ToyJoy.pages.dataset, ToyJoy.pages.data_quality  # noqa: E401,F401
from FashionWave import shell as fw_shell  # noqa: E402
from Boxify import shell as bx_shell  # noqa: E402
from TastyBites import shell as tb_shell  # noqa: E402
from GlowUp import shell as gu_shell  # noqa: E402
from ToyJoy import shell as tj_shell  # noqa: E402

import sys  # noqa: E402
# pages registered outside the top-level pages/ folder need their layout attached explicitly
for _page in dash.page_registry.values():
    if "layout" not in _page and _page["module"] in sys.modules:
        _page["layout"] = getattr(sys.modules[_page["module"]], "layout")
        _page["supplied_layout"] = _page["layout"]

SHELLS = {"fashionwave": fw_shell, "boxify": bx_shell, "tastybites": tb_shell, "glowup": gu_shell, "toyjoy": tj_shell}


def topnav():
    return html.Header(className="topnav", children=[
        dcc.Link(className="tn-brand", href="/", children=[
            html.Span("◆", className="tn-logo"), html.Span("Case Studies", className="tn-title"),
            html.Span("Business & data analytics", className="tn-sub")]),
        html.Nav(className="tn-links", children=[
            dcc.Link("Home", href="/", className="tn-link", id="tn-home"),
            *[dcc.Link([html.Span(cs["name"]), html.Span(cs["tag"].split("·")[-1].strip(), className="tn-tag")],
                       href=cs["prefix"], className="tn-link", id=f"tn-{cs['key']}") for cs in CASE_STUDIES],
        ]),
        html.A("GitHub ↗", href=GITHUB, target="_blank", className="tn-gh"),
    ])


app.layout = html.Div(children=[
    dcc.Location(id="url"),
    *[st for cs in CASE_STUDIES for st in SHELLS[cs["key"]].stores],
    topnav(),
    html.Div(id="shell", className="shell", children=[
        *[SHELLS[cs["key"]].sidebar() for cs in CASE_STUDIES],
        html.Main(className="content", children=[*[SHELLS[cs["key"]].bar() for cs in CASE_STUDIES], dash.page_container]),
    ]),
])

# show the right sidebar / filter bar for the current case study and highlight the nav
CS_CONFIG = [{"key": cs["key"], "side": cs["side_id"], "bar": cs["bar_id"]} for cs in CASE_STUDIES]
app.clientside_callback(
    """function(path){
        path = path || '/';
        const cfg = %s;
        let current = null;
        cfg.forEach(c => { if (path === '/' + c.key || path.startsWith('/' + c.key + '/')) current = c.key; });
        const show = (id, on) => { const el = document.getElementById(id); if (el) el.style.display = on ? '' : 'none'; };
        cfg.forEach(c => { show(c.side, current === c.key); show(c.bar, current === c.key); });
        const shell = document.getElementById('shell');
        if (shell) shell.classList.toggle('no-side', !current);
        document.querySelectorAll('.tn-link').forEach(a => {
            const id = a.id.replace('tn-', '');
            a.classList.toggle('active', (id === 'home' && !current) || id === current);
        });
        document.querySelectorAll('.sidebar .nav-link').forEach(a => {
            a.classList.toggle('active', a.getAttribute('href') === path);
        });
        window.scrollTo(0, 0);
        return window.dash_clientside.no_update;
    }""" % __import__("json").dumps(CS_CONFIG),
    Output("url", "hash"), Input("url", "pathname"),
)

if __name__ == "__main__":
    app.run(debug=True)
