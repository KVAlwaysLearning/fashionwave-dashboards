"""Shared building blocks: neon theme, KPI cards, chart styling, number formats."""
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


def empty_figure(msg="No data for the selected filters"):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=14, color=MUTED))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return style(fig)
