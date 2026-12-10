import dash
from dash import html, callback, Output
import plotly.express as px
from ToyJoy.shell import FILTERS
from ToyJoy.data import season_factors, SEASONS, YEARS
from ToyJoy.helpers import tj, data, CAT_COLORS, SEASON_COLORS, MONTHS
from common.ui import chart, page_header, insight, empty_figure

dash.register_page(__name__, path="/toyjoy/seasonality", name="Seasonal demand", order=3, icon="◷")

layout = html.Div([
    page_header("Seasonal demand", "When toys sell: festivals, school holidays and the back-to-school dip."),
    html.Div(id="tj-se-body"),
])


@callback(Output("tj-se-body", "children"), *FILTERS)
def update(start, end, cats, stores, xf):
    base, d, D = data(start, end, cats, stores, xf)
    if d.empty:
        return chart(empty_figure(), "full")
    w = D("Season").groupby(["Date", "Season"])["Demand"].sum().reset_index()
    f1 = px.bar(w, x="Date", y="Demand", color="Season", color_discrete_map=SEASON_COLORS, custom_data=["Season"],
                title="Weekly demand (units) coloured by season")
    f1.update_layout(bargap=0); f1.update_yaxes(title=None); f1.update_xaxes(title=None)
    y = D("Year", "MonthName").groupby(["Year", "MonthName"])["Demand"].sum().reset_index()
    y = y.assign(o=y["MonthName"].map(MONTHS.index)).sort_values(["Year", "o"])
    f2 = px.line(y, x="MonthName", y="Demand", color="Year", markers=True, category_orders={"MonthName": MONTHS, "Year": YEARS},
                 color_discrete_sequence=["#7FA889", "#00D1FF", "#39FF14"], custom_data=["Year"], title="Monthly demand: year over year")
    f2.update_yaxes(title=None); f2.update_xaxes(title=None)
    sf = season_factors(D("Season")).reset_index().rename(columns={"f": "Index"})
    sf = sf[sf["Season"] != "Regular"]
    f3 = px.bar(sf, x="Season", y="Index", color="Category", barmode="group", color_discrete_map=CAT_COLORS, custom_data=["Category"],
                category_orders={"Season": SEASONS}, title="Seasonal index by category (weekly demand ÷ regular week)")
    f3.add_hline(y=1, line_dash="dot", line_color="#7FA889"); f3.update_yaxes(title=None); f3.update_xaxes(title=None)
    cm = D("Category", "MonthName").groupby(["Category", "MonthName"])["Demand"].sum().reset_index()
    cm["Share"] = 100 * cm["Demand"] / cm.groupby("Category")["Demand"].transform("sum")
    cm = cm.assign(o=cm["MonthName"].map(MONTHS.index)).sort_values(["Category", "o"])
    f4 = px.line(cm, x="MonthName", y="Share", color="Category", markers=True, color_discrete_map=CAT_COLORS, category_orders={"MonthName": MONTHS},
                 custom_data=["Category"], title="Share of each category's yearly demand by month")
    f4.update_yaxes(title=None, ticksuffix="%"); f4.update_xaxes(title=None)
    sfi = season_factors(D("Season"))
    top = sfi.idxmax(); grow = y.groupby("Year")["Demand"].sum()
    g = (100 * (grow.iloc[-1] / grow.iloc[-2] - 1)) if len(grow) > 1 else 0
    return [
        insight(f"The biggest peak is {top[1]} for {top[0]} ({sfi.max():.1f}× a regular week). Board games and puzzles also jump in the "
                f"summer holidays (about 1.8–1.9×), while late June–early July (back to school) is the quietest time. Demand grew "
                f"{g:.0f}% in the latest year, led by online."),
        html.Div(className="grid", children=[
            tj(f1, "Season:c0", "tj-se-weekly", xf, "full", 360),
            tj(f2, "MonthName:x|Year:c0", "tj-se-yoy", xf),
            tj(f3, "Season:x|Category:c0", "tj-se-index", xf),
            tj(f4, "MonthName:x|Category:c0", "tj-se-share", xf, "full", 340),
        ]),
    ]
