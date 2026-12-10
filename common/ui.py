"""Shared UI building blocks for every case study: neon theme, KPI cards, chart styling, cross-filter charts."""
from dash import html, dcc
import plotly.graph_objects as go
import plotly.express as px

NEON = "#39FF14"
NEON_SOFT = "#00FFA3"
TEXT = "#D8FFE0"
MUTED = "#7FA889"
PALETTE = ["#39FF14", "#00FFA3", "#F5E50A", "#00D1FF", "#FF4FD8", "#9BFF7A", "#FF8A3D"]
WEEKEND_COLORS = {"Weekday": "#1E7F3A", "Weekend": "#39FF14"}
CATEGORY_COLORS = {"Clothing": "#39FF14", "Accessories": "#00D1FF", "Shoes": "#F5E50A"}
ALERT = "#FF4F6D"

px.defaults.color_discrete_sequence = PALETTE
px.defaults.template = "plotly_dark"

TABLE_CELL = {"fontFamily": "Inter, Segoe UI, Arial", "fontSize": 13, "padding": "7px 10px",
              "backgroundColor": "rgba(6,18,10,0.85)", "color": TEXT, "border": "1px solid rgba(57,255,20,0.12)",
              "textAlign": "left"}
TABLE_HEADER = {"backgroundColor": "rgba(57,255,20,0.14)", "color": NEON, "fontWeight": "600",
                "border": "1px solid rgba(57,255,20,0.3)", "textShadow": "0 0 6px rgba(57,255,20,0.6)"}
TABLE_HOVER = [{"if": {"state": "active"}, "backgroundColor": "rgba(57,255,20,0.18)", "border": f"1px solid {NEON}"}]


def inr(x):
    """Indian-style short money format: Cr / L / K."""
    x = float(x)
    if abs(x) >= 1e7:
        return f"₹{x/1e7:.2f} Cr"
    if abs(x) >= 1e5:
        return f"₹{x/1e5:.1f} L"
    if abs(x) >= 1e3:
        return f"₹{x/1e3:.1f}K"
    return f"₹{x:,.0f}"


def kpi(label, value, note=None, tone="neutral"):
    return html.Div(className=f"kpi kpi-{tone}", children=[
        html.Div(label, className="kpi-label"),
        html.Div(value, className="kpi-value"),
        html.Div(note or "", className="kpi-note"),
    ])


def style(fig, height=340, legend=True):
    fig.update_layout(
        template="plotly_dark", height=height, colorway=PALETTE,
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=10, r=10, t=78 if legend else 50, b=10),
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color=TEXT),
        title=dict(font=dict(size=15, color=NEON), x=0.01, y=0.97, yanchor="top"),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None,
                    font=dict(size=11, color=TEXT), bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#041208", bordercolor=NEON, font=dict(color=NEON, family="Inter, Segoe UI, Arial")),
    )
    fig.update_xaxes(gridcolor="rgba(57,255,20,0.08)", zerolinecolor="rgba(57,255,20,0.2)",
                     linecolor="rgba(57,255,20,0.25)", tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor="rgba(57,255,20,0.08)", zerolinecolor="rgba(57,255,20,0.2)",
                     linecolor="rgba(57,255,20,0.25)", tickfont=dict(color=MUTED))
    # glowing outlines on bars and markers
    for t in fig.data:
        if t.type == "bar":
            t.update(marker_line_color="rgba(216,255,224,0.55)", marker_line_width=1, opacity=0.9,
                     textfont_color="#03150A" if t.textposition != "outside" else TEXT)
        if t.type == "scatter" and t.mode and "lines" in t.mode:
            t.update(line_width=2.6)
        if t.type == "pie":
            t.update(marker_line_color="#020805", marker_line_width=3)
    return fig


def chart(fig, width="half"):
    return html.Div(dcc.Graph(figure=fig, config={"displayModeBar": False}), className=f"card {width}")


def insight(text):
    return html.Div(className="insight", children=[html.Span("Insight", className="insight-tag"), text])


def page_header(title, subtitle):
    return html.Div(className="page-header", children=[html.H1(title), html.P(subtitle)])


def empty_figure(msg="No data for these filters: remove a filter chip above or click Reset all"):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=14, color=MUTED))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return style(fig)


# ---------- cross-filtering helpers ----------
import pandas as pd


def parse_spec(spec):
    """'Category:x|CustomerType:c0' -> [('Category','x'), ('CustomerType','c0')]"""
    return [tuple(part.split(":")) for part in spec.split("|") if part]


def is_month(dim):
    return dim.endswith("Month")


def norm(dim, v):
    s = str(v)
    return s[:10] if is_month(dim) else s


def mark(fig, spec, xf):
    """Fade unselected points and highlight selected months in the clicked chart."""
    xf = xf or {}
    active = [(dim, src, set(map(str, xf[dim]))) for dim, src in parse_spec(spec) if xf.get(dim)]
    if not active:
        return fig
    for dim, src, sel in active:
        if is_month(dim):
            for m in sel:
                if m == "Active":
                    continue
                ts = pd.Timestamp(m)
                fig.add_vrect(x0=ts - pd.Timedelta(days=14), x1=ts + pd.Timedelta(days=14),
                              fillcolor=NEON, opacity=0.13, line_width=0, layer="below")
    for t in fig.data:
        if t.type == "pie":
            for dim, src, sel in active:
                if src == "label":
                    t.pull = [0.1 if str(l) in sel else 0 for l in t.labels]
            continue
        n = len(t.x) if t.x is not None else (len(t.y) if t.y is not None else 0)
        if not n:
            continue
        op = [1.0] * n
        for dim, src, sel in active:
            if src in ("x", "y"):
                vals = t.x if src == "x" else t.y
                keys = [norm(dim, v) for v in vals]
            elif src.startswith("c") and t.customdata is not None:
                i = int(src[1:])
                keys = [norm(dim, c[i] if hasattr(c, "__len__") and not isinstance(c, str) else c) for c in t.customdata]
            else:
                continue
            if is_month(dim) and t.type == "scatter":
                continue  # month shown with shaded band instead
            op = [o * (1.0 if k in sel else 0.22) for o, k in zip(op, keys)]
        if t.type in ("bar", "scatter"):
            t.marker.opacity = op
    return fig


def xchart(fig, spec, idx, xf, width="half", height=340, legend=True, ftype="xf"):
    """A chart whose clicks become report-level filters (ftype separates case studies)."""
    fig = mark(style(fig, height, legend), spec, xf)
    fig.update_layout(dragmode=False)
    return html.Div(className=f"card {width} clickable", children=dcc.Graph(
        id={"type": ftype, "idx": idx, "spec": spec}, figure=fig,
        config={"displayModeBar": False}))


def filter_bar_children(xf, dim_labels, side, reset_id, chip_type, month_dims=("Month",)):
    """Chips for active chart filters + sidebar filters, with a reset button."""
    chips = []
    for dim, vals in (xf or {}).items():
        for v in vals:
            label = pd.Timestamp(v).strftime("%b %Y") if (dim in month_dims and v != "Active") else v
            chips.append(html.Button([f"{dim_labels.get(dim, dim)}: {label}", html.Span(" ✕", className="chip-x")],
                                     id={"type": chip_type, "dim": dim, "val": v}, className="chip"))
    active = bool(chips or side)
    return [
        html.Span("Active filters" if active else "No filters applied: click any chart element to filter all pages",
                  className="xf-title"),
        *chips,
        *[html.Span(s, className="chip chip-side") for s in side],
        html.Button("↺ Reset all", id=reset_id, className="neon-btn reset-btn small",
                    style={} if active else {"display": "none"}),
    ]


def toggle_click(xf, spec, point):
    """Add/remove the clicked values (per dimension in spec) to the cross-filter state."""
    xf = {k: list(v) for k, v in (xf or {}).items()}
    for dim, src in parse_spec(spec):
        if src in ("x", "y", "label"):
            v = point.get(src)
        else:
            cd = point.get("customdata")
            i = int(src[1:])
            v = cd[i] if isinstance(cd, list) else cd
        if v is None:
            continue
        v = norm(dim, v)
        vals = xf.get(dim, [])
        vals = [x for x in vals if x != v] if v in vals else vals + [v]
        if vals:
            xf[dim] = vals
        else:
            xf.pop(dim, None)
    return xf


def remove_chip(xf, dim, val):
    xf = {k: list(v) for k, v in (xf or {}).items()}
    vals = [v for v in xf.get(dim, []) if v != val]
    if vals:
        xf[dim] = vals
    else:
        xf.pop(dim, None)
    return xf


def nav_links(prefix_module):
    """Sidebar links for one case study's pages, ordered by 'order'."""
    import dash
    pages = [p for p in dash.page_registry.values() if p["module"].startswith(prefix_module)]
    return [dcc.Link(html.Div([html.Span(p.get("icon", "•"), className="nav-icon"), p["name"]]),
                     href=p["relative_path"], className="nav-link")
            for p in sorted(pages, key=lambda p: p["order"])]
