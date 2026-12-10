import dash
from dash import html, callback, Output
import plotly.express as px
from GlowUp.shell import FILTERS
from GlowUp.data import summary, conv_index
from GlowUp.helpers import gu, data, CH_COLORS
from common.ui import chart, page_header, insight, empty_figure

dash.register_page(__name__, path="/glowup/timing", name="Timing & products", order=4, icon="◷")

QORDER = ["Q1 Dec–Feb", "Q2 Mar–May", "Q3 Jun–Aug", "Q4 Sep–Nov"]

layout = html.Div([
    page_header("Timing and products", "When campaigns work best, and which products respond to which season."),
    html.Div(id="gu-tm-body"),
])


@callback(Output("gu-tm-body", "children"), *FILTERS)
def update(start, end, chans, prods, xf):
    base, d, D = data(start, end, chans, prods, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    m = summary(D("Month"), "Month")
    f1 = px.bar(m, x="Month", y="ROI %", text_auto=".0f", title="ROI by campaign start month")
    f1.update_traces(marker_color=["#39FF14" if v >= m["ROI %"].median() else "#1E7F3A" for v in m["ROI %"]])
    f1.update_yaxes(title=None, ticksuffix="%"); f1.update_xaxes(title=None, dtick="M1", tickformat="%b %y")
    qc = summary(D("Quarter", "Channel"), ["Quarter", "Channel"])
    f2 = px.bar(qc, x="Quarter", y="ROI %", color="Channel", barmode="group", color_discrete_map=CH_COLORS,
                custom_data=["Channel"], category_orders={"Quarter": QORDER}, title="ROI by quarter and channel")
    f2.update_yaxes(title=None, ticksuffix="%"); f2.update_xaxes(title=None)
    pq = conv_index(D("Product", "Quarter"), ["Product", "Quarter"])
    f3 = px.bar(pq, x="Product", y="Conversion index", color="Quarter", barmode="group", custom_data=["Quarter"],
                category_orders={"Quarter": QORDER}, color_discrete_sequence=["#00D1FF", "#F5E50A", "#7FA889", "#FF4FD8"],
                title="Conversion index by product and quarter (100 = format average)")
    f3.add_hline(y=100, line_dash="dot", line_color="#7FA889")
    f3.update_yaxes(title=None); f3.update_xaxes(title=None)
    mi = conv_index(D("Month"), "Month")
    f5 = px.line(mi, x="Month", y="Conversion index", markers=True, title="Conversion index by month (100 = format average)")
    f5.add_hline(y=100, line_dash="dot", line_color="#7FA889")
    f5.update_yaxes(title=None); f5.update_xaxes(title=None, dtick="M1", tickformat="%b %y")
    th = summary(D("Theme"), "Theme").sort_values("ROI %")
    f4 = px.bar(th, x="ROI %", y="Theme", orientation="h", text_auto=".0f", title="ROI by campaign theme")
    f4.update_traces(marker_color="#00FFA3"); f4.update_xaxes(title=None, ticksuffix="%"); f4.update_yaxes(title=None)
    q = summary(d, "Quarter").set_index("Quarter")
    qi = conv_index(d, "Quarter").set_index("Quarter")["Conversion index"]
    worst = q["ROI %"].idxmin()
    msg = (f"{worst} is the weakest season: {100 * q.loc[worst, 'Spend'] / q['Spend'].sum():.0f}% of spend went there at only "
           f"{q.loc[worst, 'ROI %']:.0f}% ROI, and leads converted {100 - qi.get(worst, 100):.0f}% below their format's norm. "
           f"Oct–Nov (festive and wedding season) converts best. Seasonal products follow their season: sunscreen converts best in "
           f"Mar–Aug, lip tints in Dec–Feb and Sep–Nov.")
    return [
        insight(msg),
        html.Div(className="grid", children=[
            gu(f1, "Month:x", "gu-tm-month", xf, height=340, legend=False),
            gu(f5, "Month:x", "gu-tm-index", xf, height=340, legend=False),
            gu(f2, "Quarter:x|Channel:c0", "gu-tm-qc", xf),
            gu(f3, "Product:x|Quarter:c0", "gu-tm-pq", xf),
            gu(f4, "Theme:y", "gu-tm-theme", xf, "full", 380, legend=False),
        ]),
    ]
