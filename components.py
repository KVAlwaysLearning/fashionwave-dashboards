"""Shared building blocks: KPI cards, chart styling, number formats."""
from dash import html, dcc
import plotly.graph_objects as go
import plotly.express as px

PURPLE = "#6C3FD1"
PALETTE = ["#6C3FD1", "#E0A82E", "#2BA59A", "#E0607E", "#4C7BD9", "#8A8F99"]
WEEKEND_COLORS = {"Weekday": "#B9A6EE", "Weekend": "#6C3FD1"}
CATEGORY_COLORS = {"Clothing": "#6C3FD1", "Accessories": "#2BA59A", "Shoes": "#E0A82E"}
px.defaults.color_discrete_sequence = PALETTE
px.defaults.template = "plotly_white"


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
        template="plotly_white", height=height, colorway=PALETTE,
        margin=dict(l=10, r=10, t=78 if legend else 50, b=10),
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color="#2B2540"),
        title=dict(font=dict(size=15), x=0.01, y=0.97, yanchor="top"),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None, font=dict(size=11)),
    )
    return fig


def chart(fig, width="half"):
    return html.Div(dcc.Graph(figure=fig, config={"displayModeBar": False}), className=f"card {width}")


def insight(text):
    return html.Div(className="insight", children=[html.Span("Insight", className="insight-tag"), text])


def page_header(title, subtitle):
    return html.Div(className="page-header", children=[html.H1(title), html.P(subtitle)])


def empty_figure(msg="No data for the selected filters"):
    fig = go.Figure()
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=14, color="#8A8F99"))
    fig.update_xaxes(visible=False); fig.update_yaxes(visible=False)
    return style(fig)
