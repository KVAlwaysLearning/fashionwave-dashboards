"""Build the ToyJoy seasonal inventory PDF report. Run from the repo root."""
import sys, base64, asyncio
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np, pandas as pd
import plotly, plotly.express as px, plotly.graph_objects as go
from ToyJoy.data import (DF as d, QUALITY, kpis, by_product, season_factors, forecast, backtest, simulate, policy_table,
                         EXCESS, POST, STATUS, CAPACITY, SEASONS, YEARS, LAST)
from common.ui import inr

OUT = Path(__file__).parent
LINK = "https://case-studies.onrender.com/toyjoy"
REPO = "https://github.com/KVAlwaysLearning/case-studies/tree/main/ToyJoy"
TITLE = "Too much of some toys, too little of others · ToyJoy seasonal inventory report"
CREDITS = (f'Dashboard: <a href="{LINK}">case-studies.onrender.com/toyjoy</a><span class="sep">|</span>KV'
           f'<span class="sep">|</span>GitHub: <a href="{REPO}">KVAlwaysLearning / case-studies / ToyJoy</a>')
INK, MUTED = "#1F2A24", "#5F6B64"
PALETTE = ["#0F7A3D", "#7CC08F", "#C9A227", "#2F6F8F", "#B5523B", "#8E9A93"]
CAT = {"Action Figures": "#2F6F8F", "Puzzles": "#C9A227", "Dolls": "#A14C8C", "Board Games": "#0F7A3D"}
STAT = {"Overstocked": "#C9822A", "Stockout-prone": "#B5523B", "Balanced": "#0F7A3D"}
SEAS = {"Diwali": "#C9822A", "Christmas & New Year": "#B5523B", "Children's Day": "#A14C8C", "Summer Holidays": "#C9A227", "Back to School": "#8E9A93", "Regular": "#2F6F8F"}
MONTHS = ["Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]
RED, GREEN = "#B5523B", "#0F7A3D"
px.defaults.color_discrete_sequence = PALETTE; px.defaults.template = "plotly_white"


def style(fig, h, legend=True):
    fig.update_layout(template="plotly_white", height=h, colorway=PALETTE, paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Inter, Arial, sans-serif", size=11, color=INK), showlegend=legend,
        title=dict(font=dict(size=13, color=INK), x=0.01, y=0.97, yanchor="top"),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None, font=dict(size=10, color=MUTED)))
    fig.update_xaxes(gridcolor="#ECEFED", linecolor="#C9D1CC", tickfont=dict(color=MUTED))
    fig.update_yaxes(gridcolor="#ECEFED", linecolor="#C9D1CC", tickfont=dict(color=MUTED))
    for t in fig.data:
        if t.type == "bar":
            t.update(marker_line_width=0, textfont_color="white")
        if t.type == "scatter" and t.mode and "lines" in t.mode:
            t.update(line_width=2.4)
    return fig


def fh(fig, w=680, h=300, legend=True):
    fig = style(fig, h, legend)
    fig.update_layout(width=w, height=h, margin=dict(l=8, r=8, t=70 if legend else 44, b=8))
    return fig.to_html(full_html=False, include_plotlyjs=False, config={"staticPlot": True})


def fmt_int(v):
    return f"{int(round(v)):,}"


# ---------------- numbers ----------------
k = kpis(d)
p = by_product(d); P = p.set_index("ProductName")
cat = p.groupby("Category").agg(Revenue=("Revenue", "sum"), Units=("Units", "sum"), AvgStock=("AvgStock", "sum"),
                                AvgStockValue=("AvgStockValue", "sum"), Lost=("LostRevenue", "sum")).reindex(["Action Figures", "Puzzles", "Dolls", "Board Games"])
cat["Turnover"] = cat["Units"] * 52 / 157 / cat["AvgStock"]
cat["Stockout %"] = d.groupby("Category")["Stockout"].mean() * 100
yr = d.groupby("Year").agg(Revenue=("Revenue", "sum"), Units=("UnitsSold", "sum"))
g3 = 100 * (yr["Revenue"].iloc[2] / yr["Revenue"].iloc[1] - 1)
on_share = 100 * d.loc[d.Channel == "Online", "Revenue"].sum() / d.Revenue.sum()
inv = d.groupby("Date")["StockValue"].sum()
sf = season_factors(d)
so_season = d.groupby("Season")["Stockout"].mean() * 100
so_sy = (d.groupby(["Season", "Year"])["Stockout"].mean() * 100).unstack()
po = POST.sort_values("Excess value", ascending=False); po_x = po[po["Excess value"] > 0]
ex_now = EXCESS["Excess value"].sum()
fc = forecast(horizon=26); fc["Month"] = fc["Date"].dt.to_period("M").dt.to_timestamp()
bt, bt_tot, mape = backtest()
bias = 100 * (bt_tot["Forecast"].sum() / bt_tot["Actual"].sum() - 1)
cur, rec, cap = simulate(0.95, 4)
c_, r_ = cur.sum(numeric_only=True), rec.sum(numeric_only=True)
cs, rs = 100 * cur.StockoutRate.mean(), 100 * rec.StockoutRate.mean()
dstock = 100 * (r_.AvgStockValue / c_.AvgStockValue - 1)
pt = policy_table(0.95, 4).set_index("ProductName")
growth = ["Cricket Strategy Board Game", "3D STEM Robot Puzzle", "Galaxy Rangers Action Figure"]
fads = ["Turbo Spinner Battle Tops", "Glitter Unicorn Doll"]
overbuy = ["Princess Castle Doll Set", "Robo Warrior Transformer", "Classic Chess Deluxe", "Solar System 1000-Piece Jigsaw"]
hol = fc[fc.Date <= "2027-02-28"].groupby("ProductName")["Forecast"].sum()
ly = d[(d.Date > "2025-11-30") & (d.Date <= "2026-02-28")].groupby("ProductName")["Demand"].sum()
ex = EXCESS.set_index("ProductName")
buy = (hol + ex["Safety stock"] - ex["Stock now"]).rename("Buy")

# ---------------- charts ----------------
m = d.groupby("Month").agg(Revenue=("Revenue", "sum")).reset_index()
mi = d.groupby(["Month", "Date"])["StockValue"].sum().groupby("Month").mean().rename("Inventory value").reset_index()
m = m.merge(mi, on="Month")
f_month = px.line(m, x="Month", y=["Revenue", "Inventory value"], markers=True, title="Monthly revenue vs average inventory value",
                  color_discrete_map={"Revenue": GREEN, "Inventory value": "#C9822A"})
f_month.update_yaxes(title=None, tickprefix="₹"); f_month.update_xaxes(title=None, dtick="M6", tickformat="%b %y")
cy = d.groupby(["Year", "Category"])["Revenue"].sum().reset_index()
cy["Year"] = cy["Year"].str.slice(0, 6)
f_cy = px.bar(cy, x="Year", y="Revenue", color="Category", color_discrete_map=CAT, title="Revenue by year and category")
f_cy.update_yaxes(title=None, tickprefix="₹"); f_cy.update_xaxes(title=None)
f_ex = px.bar(po_x.sort_values("Excess value"), x="Excess value", y="ProductName", orientation="h", color="Category", color_discrete_map=CAT,
              text_auto=".3s", title="Excess stock value, end of Jan 2026")
f_ex.update_layout(barmode="relative"); f_ex.update_xaxes(title=None, tickprefix="₹"); f_ex.update_yaxes(title=None, categoryorder="total ascending")
pp = p.copy(); pp["Status"] = pp.ProductName.map(STATUS)
f_sc = px.scatter(pp, x="Turnover", y="Weeks of cover", size="AvgStockValue", color="Status", color_discrete_map=STAT, size_max=28,
                  text=pp.ProductName.where(pp["Weeks of cover"].rank(ascending=False) <= 3, ""), title="Turnover vs weeks of cover (bubble = avg stock value)")
f_sc.update_traces(textposition="middle right", textfont_size=8); f_sc.update_xaxes(title="Turnover (× per year)"); f_sc.update_yaxes(title="Weeks of cover")
lost = p.sort_values("LostRevenue").tail(10)
f_lost = px.bar(lost, x="LostRevenue", y="ProductName", orientation="h", color="Category", color_discrete_map=CAT, text_auto=".3s",
                title="Estimated lost revenue from stockouts (top 10)")
f_lost.update_layout(barmode="relative"); f_lost.update_xaxes(title=None, tickprefix="₹"); f_lost.update_yaxes(title=None, categoryorder="total ascending")
lm = d.groupby("Month")["LostRevenue"].sum().reset_index()
f_lm = px.bar(lm, x="Month", y="LostRevenue", title="Estimated lost revenue by month"); f_lm.update_traces(marker_color=RED)
f_lm.update_yaxes(title=None, tickprefix="₹"); f_lm.update_xaxes(title=None, dtick="M6", tickformat="%b %y")
w = d.groupby(["Date", "Season"])["Demand"].sum().reset_index()
f_w = px.bar(w, x="Date", y="Demand", color="Season", color_discrete_map=SEAS, title="Weekly demand (units) by season")
f_w.update_layout(bargap=0); f_w.update_yaxes(title=None); f_w.update_xaxes(title=None)
hist = d.groupby(["Month", "Category"])["Demand"].sum().reset_index().assign(Type="Actual")
fut = fc.groupby(["Month", "Category"])["Forecast"].sum().rename("Demand").reset_index().assign(Type="Forecast")
f_fc = go.Figure()
for c, g in pd.concat([hist[hist.Month >= "2025-12-01"], fut]).groupby("Category"):
    a, b = g[g.Type == "Actual"], g[g.Type == "Forecast"]
    f_fc.add_scatter(x=a.Month, y=a.Demand, mode="lines", name=c, line=dict(color=CAT[c]))
    f_fc.add_scatter(x=b.Month, y=b.Demand, mode="lines+markers", name=None, showlegend=False, line=dict(color=CAT[c], dash="dot"))
f_fc.update_layout(title="Demand by category: actual and forecast (dotted)")
f_fc.update_xaxes(dtick="M3", tickformat="%b %y")
f_bt = px.line(bt_tot.melt(id_vars="Month", var_name="Series", value_name="Units"), x="Month", y="Units", color="Series", markers=True,
               color_discrete_map={"Forecast": "#C9A227", "Actual": GREEN}, title=f"Backtest: Year 3 forecast vs actual")
f_bt.update_yaxes(title=None); f_bt.update_xaxes(title=None, dtick="M2", tickformat="%b %y")
cl = cap.reset_index().rename(columns={"index": "Store"})
cl["Current"] = 100 * cl["Current peak"] / cl["Capacity"]; cl["Recommended"] = 100 * cl["Recommended peak"] / cl["Capacity"]
f_cap = px.bar(cl.melt(id_vars="Store", value_vars=["Current", "Recommended"], var_name="Policy"), x="Store", y="value", color="Policy", barmode="group",
               text_auto=".0f", color_discrete_map={"Current": "#C9822A", "Recommended": GREEN}, title="Peak stock as % of warehouse capacity")
f_cap.add_hline(y=100, line_dash="dot", line_color=RED); f_cap.update_yaxes(title=None, ticksuffix="%"); f_cap.update_xaxes(title=None, tickfont=dict(size=9))
cur["Category"] = cur.ProductID.map(d.drop_duplicates("ProductID").set_index("ProductID")["Category"]); rec["Category"] = cur["Category"].values
cc = pd.concat([cur.groupby("Category")["AvgStockValue"].sum().rename("Current"), rec.groupby("Category")["AvgStockValue"].sum().rename("Recommended")], axis=1).reset_index()
f_cs = px.bar(cc.melt(id_vars="Category", var_name="Policy"), x="Category", y="value", color="Policy", barmode="group", text_auto=".3s",
              color_discrete_map={"Current": "#C9822A", "Recommended": GREEN}, title="Average stock value by category (Year 3 replay)")
f_cs.update_yaxes(title=None, tickprefix="₹"); f_cs.update_xaxes(title=None, tickfont=dict(size=9))

# ---------------- tables ----------------
desc = d[["UnitsSold", "UnitsInStock", "UnitCost", "UnitPrice", "Revenue", "StockValue"]].describe().T
stats_rows = "".join(f"<tr><td>{i}</td><td>{r['mean']:,.1f}</td><td>{r['50%']:,.1f}</td><td>{r['std']:,.1f}</td><td>{r['min']:,.1f}</td><td>{r['max']:,.1f}</td></tr>" for i, r in desc.iterrows())
cat_rows = "".join(f"<tr><td>{i}</td><td>{inr(r.Revenue)}</td><td>{fmt_int(r.Units)}</td><td>{inr(r.AvgStockValue)}</td><td><b>{r.Turnover:.1f}×</b></td>"
                   f"<td>{r['Stockout %']:.1f}%</td><td>{inr(r.Lost)}</td></tr>" for i, r in cat.iterrows())
po_rows = "".join(f"<tr><td>{r.ProductName}</td><td>{r.Category}</td><td>{fmt_int(r.Stock)}</td><td>{fmt_int(r['Next 13 wks demand'])}</td>"
                  f"<td class='bad'>{r['Cover (weeks)']:.0f}</td><td>{inr(r['Excess value'])}</td><td>{'Fading fad' if r.ProductName in fads else 'Over-bought for 2025 holidays'}</td></tr>"
                  for _, r in po_x.iterrows())
SEAS_ORDER = ["Christmas & New Year", "Summer Holidays", "Back to School", "Regular", "Children's Day", "Diwali"]
so_rows = "".join(f"<tr><td>{s}</td>" + "".join("<td>–</td>" if pd.isna(so_sy.loc[s, y]) else f"<td class='{'bad' if so_sy.loc[s, y] > 5 else ''}'>{so_sy.loc[s, y]:.1f}%</td>" for y in YEARS) +
                  f"<td><b>{so_season[s]:.1f}%</b></td><td>{d.loc[d.Season == s, 'LostRevenue'].sum() / 1e5:.1f} L</td></tr>" for s in SEAS_ORDER)
lost_rows = "".join(f"<tr><td>{n}</td><td>{P.loc[n, 'Stockout %']:.1f}%</td><td>{inr(P.loc[n, 'LostRevenue'])}</td><td>{P.loc[n, 'Turnover']:.1f}×</td>"
                    f"<td>{100 * ((1.4 if 'STEM' in n else 1.35 if 'Cricket' in n else 1.25) - 1):.0f}%/yr</td></tr>" for n in growth)
sf_t = sf.unstack()[["Diwali", "Christmas & New Year", "Children's Day", "Summer Holidays", "Back to School"]]
sf_rows = "".join(f"<tr><td>{c}</td>" + "".join(f"<td class='{'good' if v >= 2 else 'bad' if v < 1 else ''}'>{v:.1f}×</td>" for v in sf_t.loc[c]) + "</tr>"
                  for c in ["Action Figures", "Puzzles", "Dolls", "Board Games"])
acts = []
for n in [*growth, "Magnetic Shapes Puzzle", "Family Quiz Night"]:
    acts.append((n, "Stockout-prone", f"Raise reorder point to {fmt_int(pt.loc[n, 'Reorder point (peak week)'])} in peak weeks (now {fmt_int(pt.loc[n, 'Current reorder point'])}); " + (f"order {fmt_int(buy[n])} more for Dec–Feb" if buy[n] > 0 else "current stock covers Dec–Feb")))
for n in overbuy + fads:
    a = "Stop reordering until cover < 8 weeks; " + ("clearance bundles and online flash sales" if n in fads else "transfer to online/high-selling stores, bundle with gifts")
    acts.append((n, "Overstocked", a + (f"; surplus now {fmt_int(-buy[n])} units" if buy[n] < 0 else "")))
act_rows = "".join(f"<tr><td>{n}</td><td class='{'bad' if s == 'Stockout-prone' else 'warn'}'>{s}</td><td>{a}</td></tr>" for n, s, a in acts)
rp = pt.loc[[*growth, *overbuy[:2], *fads]]
rp_rows = "".join(f"<tr><td>{n}</td><td>{fmt_int(r['Current reorder point'])}</td><td>{fmt_int(r['Reorder point (avg week)'])}</td>"
                  f"<td>{fmt_int(r['Reorder point (peak week)'])}</td><td>{fmt_int(r['Current order qty'])}</td><td>{fmt_int(r['Order quantity'])}</td>"
                  f"<td>{fmt_int(r['Safety stock'])}</td></tr>" for n, r in rp.iterrows())

shot = base64.b64encode((OUT / "dash_overview.png").read_bytes()).decode()
plotly_js = (Path(plotly.__file__).parent / "package_data" / "plotly.min.js").read_text()
css = (OUT / "report.css").read_text() + ".warn{color:#9A6A12;font-weight:600}"


def page(n, kicker, title, body):
    return f"""<section class="page"><header class="ph"><span class="topic">{kicker}</span><span class="hco">ToyJoy</span></header>
    <h2>{title}</h2>{body}<div class="credits">{CREDITS}</div>
    <footer class="pf"><span class="ftitle">{TITLE}</span><span class="pnum">{n}<span class="ptot"> / 10</span></span></footer></section>"""


def kpi(label, val, note="", tone=""):
    return f'<div class="kpi {tone}"><div class="kl">{label}</div><div class="kv">{val}</div><div class="kn">{note}</div></div>'


pages = [f"""<section class="page cover">
  <div class="band"><div class="cover-top"><div class="logo">TJ</div><div><div class="cbrand">ToyJoy</div><div class="muted">Toys · 5 retail stores and an online shop</div></div></div>
    <h1>Too much of some toys, too little of others:<br>how should we stock?</h1>
    <p class="lead">Seasonal inventory analysis: excess stock, stockouts and lost sales, seasonal demand, a demand forecast and a new reorder policy,
    from 3 years of weekly sales and stock for 32 toys in 6 locations (Dec 2023 – Nov 2026).</p></div>
  <div class="cover-body">
    <div class="kpis">{kpi("Revenue (3 years)", inr(k['revenue']), f"{k['units']:,} units")}{kpi("Inventory turnover", f"{k['turnover']:.1f}× / yr", f"{k['weeks_cover']:.1f} weeks of cover")}
    {kpi("Excess after holidays", inr(po['Excess value'].sum()), "end of Jan 2026", "bad")}{kpi("Lost sales (est.)", inr(k['lost_revenue']), f"{k['lost_units']:,.0f} units", "bad")}</div>
    <img class="shot" src="data:image/png;base64,{shot}">
    <div class="caption">Interactive dashboard (ToyJoy overview). Nine dashboards with filters, click-to-filter, a forecast and a reorder-policy simulator.</div>
    <div class="prep">
      <div><span class="pl">Prepared by</span><span class="pvv">KV</span></div>
      <div><span class="pl">Interactive dashboard</span><a href="{LINK}">case-studies.onrender.com/toyjoy</a></div>
      <div><span class="pl">GitHub</span><a href="{REPO}">KVAlwaysLearning / case-studies / ToyJoy</a></div>
      <div><span class="pl">Report date</span><span class="pvv">December 2026</span></div>
    </div>
  </div></section>"""]

pages.append(page(2, "Summary of findings", "Executive summary", f"""
<div class="box"><b>The problem.</b> After the 2025 holiday season ToyJoy was left with <b>{inr(po['Excess value'].sum())}</b> of excess stock
({100 * po['Excess value'].sum() / po['Stock value'].sum():.0f}% of all inventory), while its fastest-growing toys kept running out. Stock is bought with a
flat reorder rule set on year-1 sales plus one big September holiday buy based on last year.</div>
<h3>Key findings</h3><ol class="findings">
<li><b>Excess is concentrated:</b> 6 products hold all of the post-holiday excess. Four were over-bought for the 2025 holidays (Princess Castle {inr(P.loc['Princess Castle Doll Set','AvgStockValue'])} average stock, {po.iloc[0]['Cover (weeks)']:.0f} weeks of cover); two are fading fads bought on last year's sales.</li>
<li><b>Stockouts hit growing lines:</b> Cricket Strategy game, 3D STEM Robot puzzle and Galaxy Rangers grow 25–40% a year but still get year-1 order sizes; they lose {inr(P.loc[growth,'LostRevenue'].sum())} of the {inr(k['lost_revenue'])} estimated lost sales.</li>
<li><b>Stockouts follow the calendar:</b> the summer holidays are the worst and getting worse ({so_sy.loc['Summer Holidays', YEARS[2]]:.1f}% of weeks in Year 3); Christmas ran out often in Year 1 ({so_sy.loc['Christmas & New Year', YEARS[0]]:.1f}%). Diwali, the only season with a pre-season buy, never ran out.</li>
<li><b>Seasonality is strong and predictable:</b> Diwali weeks sell up to {sf.max():.1f}× a regular week; summer lifts puzzles and board games ~1.9×. A seasonal forecast was within {mape:.0f}% per month and category when tested on Year 3.</li>
<li><b>Warehouses fill in September:</b> stock value swings from {inr(inv.min())} to {inr(inv.max())}; at peak, stores run at ~100% of capacity.</li></ol>
<h3>Top recommendations</h3><div class="two">
<div class="box green"><b>Quick wins (before Christmas 2026)</b><ul><li>Order more of the 3 growing lines for Dec–Feb; stop reordering the 6 overstocked toys</li>
<li>Clear fad stock through bundles and online flash sales; move premium excess to online</li><li>Pre-build stock for Christmas and summer, not only Diwali</li></ul></div>
<div class="box"><b>Long-term</b><ul><li>Switch to a forecast-based seasonal reorder point (95% service level)</li><li>Re-forecast monthly; review order sizes quarterly</li>
<li>In a Year-3 replay: stockouts {cs:.1f}% → {rs:.1f}%, average stock {dstock:+.0f}%, peak warehouse use ≤ {100 * (cap['Recommended peak'] / cap['Capacity']).max():.0f}%</li></ul></div></div>"""))

pages.append(page(3, "Business context", "Business context, KPIs and data", f"""
<div class="two"><div><h3>Objectives</h3><ul><li>Identify products with high overstock and low sales</li><li>Predict demand from seasonality and history</li>
<li>Recommend inventory adjustments to cut waste and lost sales</li></ul>
<h3>Business questions</h3><ol><li>Which products or categories have excess inventory tying up capital?</li><li>Which products are often out of stock?</li>
<li>What seasonal trends should guide stocking?</li><li>Which adjustments for underperforming and high-demand products?</li><li>How to set reorder points and quantities?</li></ol></div>
<div><h3>KPI definitions</h3><table><tr><th>KPI</th><th>Definition</th></tr>
<tr><td>Units sold / revenue</td><td>Units × price per product and period; revenue share per product</td></tr>
<tr><td>Inventory turnover</td><td>Units sold per year ÷ average units in stock</td></tr><tr><td>Weeks of cover</td><td>Average stock ÷ average weekly sales</td></tr>
<tr><td>Stockout rate</td><td>Share of product-store weeks ending at zero stock</td></tr><tr><td>Lost sales</td><td>Usual in-stock sales − actual sales in stockout weeks</td></tr>
<tr><td>Excess inventory value</td><td>Stock above 1.25 × next 13 weeks' demand, at cost</td></tr><tr><td>Seasonal index</td><td>Weekly demand in a season ÷ a regular week</td></tr></table></div></div>
<h3>Data and cleaning</h3><table><tr><th>Item</th><th>Detail</th></tr>
<tr><td>Dataset</td><td>toyjoy_inventory.csv: {QUALITY['raw_rows']:,} weekly rows; 32 products in 4 categories × 6 locations (5 stores + online) × 157 weeks, 3 Dec 2023 – 29 Nov 2026</td></tr>
<tr><td>Columns</td><td>ProductID, ProductName, Category, StoreID, Date, UnitsSold, UnitsInStock, UnitCost, UnitPrice, Season (ProductID appears twice in the brief; once in the data)</td></tr>
<tr><td>Duplicates</td><td>{QUALITY['duplicates']} exact duplicate rows removed</td></tr>
<tr><td>Inconsistent categories</td><td>{QUALITY['bad_category']} labels such as "action figures", "Boardgames", "PUZZLES " → 4 standard names</td></tr>
<tr><td>Missing stock counts</td><td>{QUALITY['missing_stock']} blanks filled by interpolating the same product-store's neighbouring weeks; flagged</td></tr></table>
<h3>Assumptions</h3><ul class="small"><li>Synthetic dataset built for this case study; years run Dec–Nov so each holds one Diwali and one Christmas. Amounts in ₹.</li>
<li>Seasons follow the Indian calendar (Diwali, Christmas &amp; New Year, Children's Day, summer holidays, back to school). Supplier lead time 2 weeks, weekly review.</li>
<li>Warehouse capacity (units): {', '.join(f'{s.split("-")[1]} {v:,}' for s, v in CAPACITY.items())}. Holding cost 25% of stock value per year.</li>
<li>Tools: Python (pandas, Plotly) in Google Colab; dashboards with Plotly Dash on Render.</li></ul>"""))

pages.append(page(4, "Exploratory data analysis", "Exploratory analysis: sales, stock and trends", f"""
<table><tr><th>Field (per product-store week)</th><th>Mean</th><th>Median</th><th>Std dev</th><th>Min</th><th>Max</th></tr>{stats_rows}</table>
<table><tr><th>Category</th><th>Revenue (3 yrs)</th><th>Units</th><th>Avg stock value</th><th>Turnover</th><th>Stockout rate</th><th>Lost sales</th></tr>{cat_rows}</table>
<div class="two">{fh(f_month, 330, 260)}{fh(f_cy, 330, 260)}</div>
<div class="three"><div class="box"><b>Growth.</b> Revenue grew {g3:.0f}% in Year 3 to {inr(yr['Revenue'].iloc[2])}. Online is {on_share:.0f}% of revenue and grows ~20% a year.</div>
<div class="box"><b>Stock swings.</b> Inventory value jumps every September (holiday buy) to about twice monthly revenue, then drains by Jan–Feb.</div>
<div class="box"><b>Turnover {k['turnover']:.1f}×.</b> Puzzles and board games turn fastest ({cat.loc['Puzzles','Turnover']:.1f}×) and run out most; dolls turn slowest ({cat.loc['Dolls','Turnover']:.1f}×).</div></div>"""))

pages.append(page(5, "Q1 · Excess inventory", "Q1 · Which products tie up capital?", f"""
<div class="kpis">{kpi("Excess after holidays", inr(po['Excess value'].sum()), f"of {inr(po['Stock value'].sum())} stock, Jan 2026", "bad")}
{kpi("Products with 20+ weeks of cover", f"{int((po['Cover (weeks)'] > 20).sum())}", "end of Jan 2026", "bad")}
{kpi("Holding cost (3 years)", inr(k['carry_cost']), "25% of stock value / yr", "bad")}{kpi("Excess now (Nov 2026)", inr(ex_now), "vs Dec–Feb forecast")}</div>
<div class="two">{fh(f_ex, 330, 280)}{fh(f_sc, 330, 280)}</div>
<table><tr><th>Product</th><th>Category</th><th>Stock (Jan 26)</th><th>Next 13 wks demand</th><th>Weeks of cover</th><th>Excess value</th><th>Cause</th></tr>{po_rows}</table>
<ul class="small"><li><b>Over-buying for the holidays:</b> four premium toys (Princess Castle, Robo Warrior, Chess Deluxe, Solar System jigsaw) were bought for a 2025 promotion
that didn't lift demand; they came out of the season with 30–44 weeks of stock. They are also the most expensive items, so each unit ties up more cash.</li>
<li><b>Fading fads:</b> Turbo Spinner Tops and Glitter Unicorn sales fall 35–45% a year, but the holiday buy is based on last year's sales, so stock piles up. They turn only
{P.loc['Turbo Spinner Battle Tops','Turnover']:.1f}× and {P.loc['Glitter Unicorn Doll','Turnover']:.1f}× a year (average {k['turnover']:.1f}×).</li>
<li>By category, <b>dolls</b> tie up the most capital relative to sales (lowest turnover); action figures hold the largest stock value overall.</li></ul>"""))

pages.append(page(6, "Q2 · Stockouts", "Q2 · Which products run out, and when?", f"""
<div class="kpis">{kpi("Stockout weeks", f"{int(d['Stockout'].sum()):,}", f"{k['stockout_rate']:.1f}% of product-store weeks", "bad")}{kpi("Lost units (est.)", f"{k['lost_units']:,.0f}")}
{kpi("Lost revenue (est.)", inr(k['lost_revenue']), f"profit lost {inr(k['lost_profit'])}", "bad")}{kpi("Growing lines' share", f"{100 * P.loc[growth,'LostRevenue'].sum() / k['lost_revenue']:.0f}%", "of lost revenue")}</div>
<div class="two">{fh(f_lost, 330, 290)}{fh(f_lm, 330, 290, legend=False)}</div>
<div class="two"><div><h3>Stockout rate by season and year</h3><table><tr><th>Season</th><th>Year 1</th><th>Year 2</th><th>Year 3</th><th>All</th><th>Lost ₹</th></tr>{so_rows}</table></div>
<div><h3>Most affected products</h3><table><tr><th>Product</th><th>Stockout rate</th><th>Lost revenue</th><th>Turnover</th><th>Demand growth</th></tr>{lost_rows}</table>
<ul class="small"><li><b>Why:</b> reorder points and order sizes were set on year-1 demand and never updated, so growing toys run short every peak.</li>
<li>Summer has <b>no pre-season build</b>, and Christmas relies on whatever is left of the September buy after Diwali.</li><li>Stockouts are rising: summer stockouts reached {so_sy.loc['Summer Holidays', YEARS[2]]:.1f}% in Year 3.</li></ul></div></div>"""))

pages.append(page(7, "Q3 · Seasonal trends", "Q3 · Seasonal demand and the forecast", f"""
{fh(f_w, 680, 220)}
<table><tr><th>Seasonal index (× regular week)</th><th>Diwali</th><th>Christmas &amp; New Year</th><th>Children's Day</th><th>Summer holidays</th><th>Back to school</th></tr>{sf_rows}</table>
<div class="two">{fh(f_fc, 330, 270)}{fh(f_bt, 330, 270)}</div>
<ul class="small"><li><b>Diwali</b> is the biggest peak for action figures (3.0×) and dolls (2.8×); <b>Christmas</b> lifts board games most (2.4×); <b>summer holidays</b> lift puzzles and board games ~1.9×; back to school (mid-Jun – early Jul) is the low point (0.7×).</li>
<li><b>Forecast method:</b> each product-store's recent demand with seasons removed × damped trend × the category's seasonal index. Backtest on Year 3: {mape:.1f}% average error by month and category, slightly low ({bias:+.0f}%), so plan with a small upward buffer.</li>
<li><b>Next 6 months:</b> {fmt_int(fc['Forecast'].sum())} units; peaks in December (Christmas) and May (summer holidays). Growing lines need 25–30% more than last Dec–Feb.</li></ul>"""))

pages.append(page(8, "Q4 · Inventory adjustments", "Q4 · Adjustments for underperforming and high-demand toys", f"""
<table><tr><th>Product</th><th>Status</th><th>Adjustment</th></tr>{act_rows}</table>
<div class="two"><div class="box"><b>Underperformers (overstocked)</b><ul class="small"><li>Freeze purchase orders until cover falls below 8 weeks</li>
<li>Bundle fads with best-sellers ("buy Galaxy Rangers, get Spinner Tops at 50%")</li><li>Move premium surplus to the online store, which sells 2× a store</li>
<li>Discount only after Christmas, so full-price holiday sales come first</li><li>Phase out Turbo Spinner Tops and Glitter Unicorn next year</li></ul></div>
<div class="box green"><b>High-demand toys</b><ul class="small"><li>Raise reorder points before Christmas and summer, not just Diwali</li>
<li>Order Dec–Feb needs now: Cricket Strategy +{fmt_int(max(buy['Cricket Strategy Board Game'], 0))}, 3D STEM Robot +{fmt_int(max(buy['3D STEM Robot Puzzle'], 0))}, Galaxy Rangers +{fmt_int(max(buy['Galaxy Rangers Action Figure'], 0))} units</li>
<li>Agree faster or split deliveries with their suppliers</li><li>Give online the largest share: it grows fastest and stocks out most often</li></ul></div></div>
<p class="note">Order quantities come from the Dec 2026 – Feb 2027 forecast + safety stock − stock on hand (all stores). The dashboard's Demand forecast page lists every product.</p>"""))

pages.append(page(9, "Q5 · Reorder policy", "Q5 · Smarter reorder points and quantities", f"""
<div class="kpis">{kpi("Stockout rate", f"{cs:.1f}% → {rs:.1f}%", "Year 3 replay", "good")}{kpi("Lost revenue", f"{inr(c_.LostRevenue)} → {inr(r_.LostRevenue)}", "estimated", "good")}
{kpi("Average stock value", f"{inr(c_.AvgStockValue)} → {inr(r_.AvgStockValue)}", f"{dstock:+.0f}%", "good")}{kpi("Holding cost saved", inr((c_.AvgStockValue - r_.AvgStockValue) * .25), "per year")}</div>
<div class="box"><b>Policy (reviewed weekly per product and store).</b> Reorder point = forecast demand for the next 3 weeks (2-week lead time + 1 review week) + safety stock.
Safety stock = 1.65 (95% service level) × week-to-week spread of deseasonalised demand × season index × √3. When stock falls to the reorder point, order up to the
reorder point + 4 weeks of forecast. Because the forecast rises ahead of each peak, stock builds 2–4 weeks before Diwali, Christmas and summer, instead of one big
September buy based on last year.</div>
<div class="two">{fh(f_cap, 330, 260)}{fh(f_cs, 330, 260)}</div>
<table><tr><th>Product (all stores)</th><th>Current ROP</th><th>New ROP (avg wk)</th><th>New ROP (peak wk)</th><th>Current order</th><th>New order</th><th>Safety stock</th></tr>{rp_rows}</table>
<p class="note">Replay: Year 3 demand (sales + estimated lost sales) run through the new policy, using a forecast built only from Years 1–2. Real gains will be smaller
because estimated demand is smoother than reality. Raise the service level to 98% for the top 10 sellers; 90% is enough for slow movers.</p>"""))

pages.append(page(10, "Action plan", "Recommendations and action plan", f"""
<div class="two"><div class="box green"><b>Quick wins (next 4–8 weeks)</b><ol class="small">
<li><b>Christmas buy now</b> for the 3 growing lines and top sellers; online gets the largest share.</li>
<li><b>Freeze orders</b> on the 6 overstocked toys; run bundles and online flash sales after Christmas.</li>
<li><b>Transfer stock</b> between stores weekly: from slow stores to Online, Mumbai and Delhi.</li>
<li><b>Lock data entry:</b> fixed category list and mandatory weekly stock counts.</li>
<li><b>Weekly exception report:</b> any item under 2 weeks or over 20 weeks of cover.</li></ol></div>
<div class="box"><b>Long-term (3–12 months)</b><ol class="small"><li><b>Seasonal forecasting</b> each month by product and store, using the dashboard's method.</li>
<li><b>Forecast-based reorder points</b> and order-up-to levels; service level by ABC class (98% / 95% / 90%).</li>
<li><b>Replace the single September buy</b> with staged builds before Diwali, Christmas and summer.</li><li><b>Supplier terms:</b> smaller, more frequent orders for fast movers; return or sale-or-return deals for fads.</li>
<li><b>Lifecycle reviews:</b> flag toys whose sales fall 20%+ year on year and stop holiday pre-buys for them.</li></ol></div></div>
<h3>How success will be measured (next 2 holiday seasons)</h3>
<table><tr><th>KPI</th><th>Now</th><th>Target</th></tr>
<tr><td>Inventory turnover</td><td>{k['turnover']:.1f}× / yr</td><td>8× / yr</td></tr>
<tr><td>Stockout rate (all weeks / Christmas / summer)</td><td>{k['stockout_rate']:.1f}% / {so_season['Christmas & New Year']:.1f}% / {so_season['Summer Holidays']:.1f}%</td><td>&lt; 1% / &lt; 2% / &lt; 2%</td></tr>
<tr><td>Excess stock after the holidays (end of Jan)</td><td>{inr(po['Excess value'].sum())}</td><td>&lt; ₹5 L</td></tr>
<tr><td>Estimated lost sales per year</td><td>{inr(k['lost_revenue'] / 3)}</td><td>&lt; ₹2 L</td></tr>
<tr><td>Peak warehouse use</td><td>~{100 * (cap['Current peak'] / cap['Capacity']).max():.0f}%</td><td>≤ 85%</td></tr>
<tr><td>Forecast error (month × category)</td><td>{mape:.1f}%</td><td>&lt; 8%</td></tr></table>
<div class="box"><b>Interactive dashboard</b>: <a href="{LINK}">case-studies.onrender.com/toyjoy</a><br><span class="small">Overview, Excess inventory, Stockouts &amp; lost sales,
Seasonal demand, Demand forecast, Reorder policy (with service-level simulator), Products &amp; stores, Dataset and Data &amp; assumptions. Clicking any chart filters every page.</span></div>"""))

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>ToyJoy seasonal inventory report</title><style>{css}</style>
<script>{plotly_js}</script></head><body>{''.join(pages)}</body></html>"""
(OUT / "report.html").write_text(html)


async def to_pdf():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page()
        await pg.goto(f"file://{OUT/'report.html'}"); await pg.wait_for_timeout(4000)
        await pg.pdf(path=str(OUT / "ToyJoy_Seasonal_Inventory_Report.pdf"), format="A4", print_background=True,
                     margin=dict(top="0", bottom="0", left="0", right="0"))
        await b.close()
asyncio.run(to_pdf()); (OUT / "report.html").unlink(); print("done")
