"""Build the FashionWave PDF report (HTML -> PDF with Chromium)."""
import sys, base64, asyncio
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import pandas as pd
import plotly.express as px
import plotly
from FashionWave.data import DF as d, QUALITY, kpis, avg_daily_sales
from common.ui import inr

# ---------- light, print-friendly chart theme ----------
INK, MUTED, ACCENT = "#1F2A24", "#5F6B64", "#0F7A3D"
PALETTE = ["#0F7A3D", "#7CC08F", "#C9A227", "#2F6F8F", "#B5523B", "#8E9A93"]
CATEGORY_COLORS = {"Clothing": "#0F7A3D", "Accessories": "#2F6F8F", "Shoes": "#C9A227"}
WEEKEND_COLORS = {"Weekday": "#A9D4B5", "Weekend": "#0F7A3D"}
STORE_COLORS = {"Bottom 10%": "#C0392B", "Other stores": "#9CCBA9"}
px.defaults.color_discrete_sequence = PALETTE
px.defaults.template = "plotly_white"

def style(fig, height=340, legend=True):
    fig.update_layout(template="plotly_white", height=height, colorway=PALETTE,
        paper_bgcolor="white", plot_bgcolor="white",
        font=dict(family="Inter, Arial, sans-serif", size=11, color=INK),
        title=dict(font=dict(size=13, color=INK), x=0.01, y=0.97, yanchor="top"),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, title=None, font=dict(size=10, color=MUTED)))
    fig.update_xaxes(gridcolor="#ECEFED", linecolor="#C9D1CC", tickfont=dict(color=MUTED), zerolinecolor="#C9D1CC")
    fig.update_yaxes(gridcolor="#ECEFED", linecolor="#C9D1CC", tickfont=dict(color=MUTED), zerolinecolor="#C9D1CC")
    for t in fig.data:
        if t.type == "bar":
            t.update(marker_line_width=0, textfont_color="white" if t.textposition != "outside" else INK)
        if t.type == "scatter" and t.mode and "lines" in t.mode:
            t.update(line_width=2.4)
    return fig

OUT = Path(__file__).parent
LINK = "https://case-studies.onrender.com/fashionwave"
REPO = "https://github.com/KVAlwaysLearning/case-studies/tree/main/FashionWave"
CREDITS = (f'Dashboard: <a href="{LINK}">case-studies.onrender.com/fashionwave</a>'
           f'<span class="sep">|</span>KV<span class="sep">|</span>GitHub: <a href="{REPO}">KVAlwaysLearning / case-studies / FashionWave</a>')

def fig_html(fig, w=680, h=300, legend=True):
    fig = style(fig, h, legend)
    fig.update_layout(width=w, height=h, margin=dict(l=8, r=8, t=70 if legend else 44, b=8))
    return fig.to_html(full_html=False, include_plotlyjs=False, config={"staticPlot": True})

k = kpis(d)
ads = avg_daily_sales(d)
inv = d.groupby("InvoiceNo").agg(ct=("CustomerType", "first"), seg=("Segment", "first"), R=("Revenue", "sum"),
                                 P=("Profit", "sum"), Disc=("Discount", "mean"), It=("Quantity", "sum"),
                                 dt=("DayType", "first"))
pct = lambda x: f"{x:.1f}%"

# ---------- charts ----------
m = d.groupby("Month")[["Revenue", "Profit"]].sum().reset_index()
f_month = px.line(m, x="Month", y=["Revenue", "Profit"], markers=True, title="Monthly sales and profit (Dec 2024 – Nov 2026)")
f_month.update_yaxes(title=None, tickprefix="₹"); f_month.update_xaxes(title=None)
for mo in ["2025-10-01", "2026-10-01"]:
    f_month.add_vrect(x0=pd.Timestamp(mo) - pd.Timedelta(days=15), x1=pd.Timestamp(mo) + pd.Timedelta(days=45),
                      fillcolor="#0F7A3D", opacity=0.08, line_width=0, layer="below")

c = d.groupby("Category").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"), Units=("Quantity", "sum")).reset_index()
c["Margin %"] = 100 * c["Profit"] / c["Revenue"]
cl = c.melt(id_vars="Category", value_vars=["Revenue", "Profit"], var_name="Measure")
f_cat = px.bar(cl, x="Category", y="value", color="Measure", barmode="group", text_auto=".3s", title="Revenue and profit by category")
f_cat.update_yaxes(title=None, tickprefix="₹"); f_cat.update_xaxes(title=None)
f_catm = px.bar(c.sort_values("Margin %"), x="Category", y="Margin %", color="Category", color_discrete_map=CATEGORY_COLORS,
                text_auto=".1f", title="Profit margin by category")
f_catm.update_yaxes(title=None, ticksuffix="%"); f_catm.update_xaxes(title=None)

daily = d.groupby(["Day", "DayName"], observed=True)["Revenue"].sum().reset_index()
dow = daily.groupby("DayName", observed=True)["Revenue"].mean().reset_index()
dow["Type"] = dow["DayName"].astype(str).isin(["Saturday", "Sunday"]).map({True: "Weekend", False: "Weekday"})
f_dow = px.bar(dow, x="DayName", y="Revenue", color="Type", color_discrete_map=WEEKEND_COLORS, text_auto=".3s",
               title="Average daily sales by day of week")
f_dow.update_yaxes(title=None, tickprefix="₹"); f_dow.update_xaxes(title=None)
mix = d.drop_duplicates("InvoiceNo").groupby(["DayType", "CustomerType"]).size().reset_index(name="n")
mix = mix[mix.CustomerType != "Unknown"]
mix["Share %"] = 100 * mix["n"] / mix.groupby("DayType")["n"].transform("sum")
f_mix = px.bar(mix, x="DayType", y="Share %", color="CustomerType", barmode="stack", text_auto=".0f",
               title="Customer mix (share of transactions)")
f_mix.update_yaxes(title=None, ticksuffix="%"); f_mix.update_xaxes(title=None)

b = d.groupby("DiscountBand", observed=True).agg(R=("Revenue", "sum"), P=("Profit", "sum"), L=("Revenue", "size"), U=("Quantity", "sum")).reset_index()
b["Margin %"] = 100 * b["P"] / b["R"]; b["Units per line"] = b["U"] / b["L"]; b["Share %"] = 100 * b["R"] / b["R"].sum()
b["DiscountBand"] = b["DiscountBand"].astype(str)
f_band = px.bar(b, x="DiscountBand", y="Margin %", text_auto=".1f", title="Profit margin by discount level")
f_band.update_traces(marker_color="#0F7A3D"); f_band.update_yaxes(title=None, ticksuffix="%"); f_band.update_xaxes(title=None)
cb = d.groupby(["Category", "DiscountBand"], observed=True).agg(R=("Revenue", "sum"), P=("Profit", "sum")).reset_index()
cb["Margin %"] = 100 * cb["P"] / cb["R"]; cb["DiscountBand"] = cb["DiscountBand"].astype(str)
f_bandc = px.line(cb, x="DiscountBand", y="Margin %", color="Category", markers=True, color_discrete_map=CATEGORY_COLORS,
                  title="Margin by discount level and category")
f_bandc.update_yaxes(title=None, ticksuffix="%"); f_bandc.update_xaxes(title=None)
f_bandc.add_hline(y=0, line_color="#C0392B", line_dash="dot")

s = d.groupby("StoreID").agg(R=("Revenue", "sum"), P=("Profit", "sum"), I=("InvoiceNo", "nunique"), Disc=("Discount", "mean")).reset_index()
s["Margin %"] = 100 * s["P"] / s["R"]; s["AOV"] = s["R"] / s["I"]
cash = d.drop_duplicates("InvoiceNo").groupby("StoreID")["PaymentMode"].apply(lambda x: 100 * (x == "Cash").mean())
s["Cash %"] = s["StoreID"].map(cash)
s["Status"] = s["R"].le(s["R"].quantile(0.10)).map({True: "Bottom 10%", False: "Other stores"})
s = s.sort_values("R", ascending=False)
f_store = px.bar(s, x="StoreID", y="R", color="Status", color_discrete_map=STORE_COLORS,
                 title="Sales by store (2 years)")
f_store.update_yaxes(title=None, tickprefix="₹"); f_store.update_xaxes(title=None, tickangle=-90, tickfont=dict(size=9))
f_sdisc = px.scatter(s, x="Disc", y="Margin %", size="R", color="Status", color_discrete_map=STORE_COLORS,
                     title="Average discount vs margin by store")
f_sdisc.update_xaxes(title="Avg discount", ticksuffix="%"); f_sdisc.update_yaxes(title="Margin", ticksuffix="%")

sg = inv[inv.seg != "Unknown"].groupby("seg").agg(n=("R", "size"), AOV=("R", "mean"), R=("R", "sum"), P=("P", "sum")).reset_index()
sg["Margin %"] = 100 * sg["P"] / sg["R"]; sg["Rev %"] = 100 * sg["R"] / sg["R"].sum(); sg["Ord %"] = 100 * sg["n"] / sg["n"].sum()
f_seg = px.scatter(sg, x="AOV", y="Margin %", size="R", color="seg", text="seg", title="Segments: order value vs margin")
pos = {"Loyal regular": "bottom center", "New full-price": "top center", "Loyal high-value": "top center", "Deal seekers": "bottom center"}
for t in f_seg.data: t.textposition = pos.get(t.name, "top center")
f_seg.update_xaxes(title="Average order value", tickprefix="₹", range=[1500, 11500]); f_seg.update_yaxes(title="Margin", ticksuffix="%", range=[24, 45])
segmix = inv[inv.seg != "Unknown"].groupby(["dt", "seg"]).size().reset_index(name="n")
segmix["Share %"] = 100 * segmix["n"] / segmix.groupby("dt")["n"].transform("sum")
f_segmix = px.bar(segmix, x="dt", y="Share %", color="seg", barmode="stack", text_auto=".0f", title="Segment mix: weekday vs weekend")
f_segmix.update_yaxes(title=None, ticksuffix="%"); f_segmix.update_xaxes(title=None)
f_segmix.update_layout(uniformtext_minsize=9, uniformtext_mode="hide")

# ---------- numbers used in text ----------
wd, we = ads["Weekday"], ads["Weekend"]
g = d.groupby("DayType").agg(R=("Revenue", "sum"), P=("Profit", "sum"), Disc=("Discount", "mean"), I=("InvoiceNo", "nunique"))
g["m"] = 100 * g.P / g.R; g["aov"] = g.R / g.I
ret_share = pd.crosstab(inv.dt, inv.ct, normalize="index") * 100
ct = inv.groupby("ct").agg(aov=("R", "mean"), items=("It", "mean"), R=("R", "sum"))
y1 = d[d.Day < "2025-12-01"]; y2 = d[d.Day >= "2025-12-01"]
yoy = 100 * (y2.Revenue.sum() / y1.Revenue.sum() - 1)
fest = d.groupby("Day").Revenue.sum()
fest_lift = 100 * (fest[fest.index.month.isin([10, 11])].mean() / fest[~fest.index.month.isin([10, 11])].mean() - 1)
br = d[d.PolicyBreach]; br20 = (br.Quantity * br.UnitPrice * 0.8 - br.Cost).sum()
pay = d.drop_duplicates("InvoiceNo").groupby([d.drop_duplicates("InvoiceNo").Date.dt.year, "PaymentMode"]).size().unstack()
pay = pay.div(pay.sum(1), axis=0) * 100
p = d.groupby(["ProductID", "Category"]).agg(R=("Revenue", "sum"), P=("Profit", "sum"), U=("Quantity", "sum")).reset_index()
p["m"] = 100 * p.P / p.R
weak = p.sort_values("m").head(6)
low5 = s.sort_values("R").head(5)
avg = s[["R", "I", "Disc", "Margin %", "AOV", "Cash %"]].mean()
bm = b.set_index("DiscountBand")
cbm = cb.pivot(index="Category", columns="DiscountBand", values="Margin %")
target = we * 1.15
desc = d[["Quantity", "UnitPrice", "Discount", "CostPerUnit", "Revenue", "Profit"]].describe().T

def rows(df, cols):
    return "".join("<tr>" + "".join(f"<td>{r[c]}</td>" for c in cols) + "</tr>" for _, r in df.iterrows())

stats_rows = "".join(
    f"<tr><td>{i}</td><td>{r['mean']:,.1f}</td><td>{r['50%']:,.1f}</td><td>{r['std']:,.1f}</td><td>{r['min']:,.1f}</td><td>{r['max']:,.1f}</td></tr>"
    for i, r in desc.iterrows())
weak_rows = "".join(f"<tr><td>{r.ProductID}</td><td>{r.Category}</td><td>{inr(r.R)}</td><td>{r.U:,}</td><td class='bad'>{r.m:.1f}%</td></tr>" for r in weak.itertuples())
store_rows = "".join(f"<tr><td>{r.StoreID}</td><td>{inr(r.R)}</td><td>{r.I:,}</td><td>{inr(r.AOV)}</td><td>{r.Disc:.1f}%</td><td>{r._6:.1f}%</td><td>{r._8:.0f}%</td></tr>" for r in low5.itertuples())
band_rows = "".join(f"<tr><td>{r.DiscountBand}</td><td>{r._6:.1f}%</td><td>{r._8:.1f}%</td><td>{r._7:.2f}</td></tr>" for r in b.itertuples())
seg_desc = {
    "Loyal high-value": ("Returning, order in top 25% by value", "VIP tier: early access, free alterations, birthday offers; no blanket discounts"),
    "Loyal regular": ("Returning, other orders", "Points multipliers and 'buy 2' bundles to lift basket size; weekend reminders"),
    "New full-price": ("New, discount under 20%", "Welcome-back voucher on next visit (5–10%) to convert into returning"),
    "Deal seekers": ("New, average discount 20%+", "Bundles and clearance only; steer to Accessories; never above 20% on Shoes"),
}
seg_rows = "".join(
    f"<tr><td><b>{r.seg}</b><br><span class='muted'>{seg_desc[r.seg][0]}</span></td><td>{r._8:.0f}%</td><td>{r._7:.0f}%</td><td>{inr(r.AOV)}</td><td>{r._6:.1f}%</td><td>{seg_desc[r.seg][1]}</td></tr>"
    for r in sg.sort_values("R", ascending=False).itertuples())

shot = base64.b64encode((OUT / "dash_overview.png").read_bytes()).decode()
plotly_js = (Path(plotly.__file__).parent / "package_data" / "plotly.min.js").read_text()
css = (OUT / "report.css").read_text()

def page(n, title, body, kicker=""):
    return f"""<section class="page"><header class="ph"><span class="topic">{kicker}</span><span class="hco">FashionWave</span></header>
    <h2>{title}</h2>{body}
    <div class="credits">{CREDITS}</div>
    <footer class="pf"><span class="ftitle">What drives sales, profit and weekend performance at FashionWave · Sales analysis report</span>
    <span class="pnum">{n}<span class="ptot"> / 10</span></span></footer></section>"""

def kpi(label, val, note="", tone=""):
    return f'<div class="kpi {tone}"><div class="kl">{label}</div><div class="kv">{val}</div><div class="kn">{note}</div></div>'

pages = []
# 1 cover
pages.append(f"""<section class="page cover">
  <div class="band">
    <div class="cover-top"><div class="logo">FW</div><div><div class="cbrand">FashionWave</div><div class="muted">Retail chain · 50 stores across India</div></div></div>
    <h1>What drives sales, profit and<br>weekend performance at FashionWave</h1>
    <p class="lead">Business case study: exploratory data analysis, insights and recommendations from two years of
    store transactions (Dec 2024 – Nov 2026).</p>
  </div>
  <div class="cover-body">
    <div class="kpis">{kpi("Total sales", inr(k['revenue']))}{kpi("Profit", inr(k['profit']), f"{k['margin']:.1f}% margin")}
    {kpi("Avg order value", inr(k['aov']))}{kpi("Weekend ÷ weekday", f"{k['wk_ratio']:.2f}×", "avg daily sales", "bad")}</div>
    <img class="shot" src="data:image/png;base64,{shot}">
    <div class="caption">Interactive dashboard (Overview page). Eight dashboards with filters and click-to-filter across all pages.</div>
    <div class="prep">
      <div><span class="pl">Prepared by</span><span class="pvv">KV</span></div>
      <div><span class="pl">Interactive dashboard</span><a href="{LINK}">case-studies.onrender.com/fashionwave</a></div>
      <div><span class="pl">GitHub</span><a href="{REPO}">KVAlwaysLearning / case-studies / FashionWave</a></div>
      <div><span class="pl">Report date</span><span class="pvv">December 2026</span></div>
    </div>
  </div>
</section>""")

# 2 executive summary
pages.append(page(2, "Executive summary", f"""
<div class="box"><b>The problem.</b> Weekday sales are steady, but weekends are not adding the lift a fashion retailer
expects: an average weekend day earns <b>{inr(we)}</b> vs <b>{inr(wd)}</b> on a weekday (<b>{k['wk_ratio']:.2f}×</b>).
Management wants weekend sales up <b>15% next quarter</b>, better product profitability and a clear discount policy.</div>
<h3>Key findings</h3>
<ol class="findings">
<li><b>Weekends are discounted more but don't sell more.</b> Weekend discount averages {g.loc['Weekend','Disc']:.1f}% vs {g.loc['Weekday','Disc']:.1f}%,
margin is lower ({g.loc['Weekend','m']:.1f}% vs {g.loc['Weekday','m']:.1f}%), and only {ret_share.loc['Weekend','Returning']:.0f}% of weekend orders come from returning customers (weekday {ret_share.loc['Weekday','Returning']:.0f}%).</li>
<li><b>Discounts give away profit without buying volume.</b> Margin falls from {bm.loc['No discount','Margin %']:.1f}% at full price to
{bm.loc['21-30%','Margin %']:.1f}% at 21–30% off, while units per order line rise only {100*(bm.loc['21-30%','Units per line']/bm.loc['No discount','Units per line']-1):.0f}%. {inr((d.GrossSales-d.Revenue).sum())} was given away in discounts.</li>
<li><b>{len(br):,} sales broke the 30% discount policy</b>, earning just {bm.loc['>30% (breach)','Margin %']:.1f}% margin; Shoes sold above 30% off lose money ({cbm.loc['Shoes','>30% (breach)']:.1f}%).</li>
<li><b>Clothing drives revenue, Accessories drive margin.</b> Clothing is {100*c.set_index('Category').loc['Clothing','Revenue']/c.Revenue.sum():.0f}% of sales; Accessories earn {c.set_index('Category').loc['Accessories','Margin %']:.0f}% margin vs {c.set_index('Category').loc['Shoes','Margin %']:.0f}% for Shoes. Six products earn under 10% margin.</li>
<li><b>Five stores (S07, S13, S22, S36, S44) are underperforming</b>: about half the transactions of an average store with the deepest discounts. Basket size is normal, so the problem is footfall.</li>
<li><b>Returning customers are worth {100*(ct.loc['Returning','aov']/ct.loc['New','aov']-1):.0f}% more per order</b> ({inr(ct.loc['Returning','aov'])} vs {inr(ct.loc['New','aov'])}) and generate {100*ct.loc['Returning','R']/inv.R.sum():.0f}% of revenue.</li>
</ol>
<h3>Top recommendations</h3>
<div class="two">
<div class="box green"><b>Quick wins (0–4 weeks)</b><ul><li>Enforce the 30% cap at the till; cap Shoes at 15%</li>
<li>Replace blanket weekend markdowns with bundles and double loyalty points</li><li>Weekend reminders to returning customers every Friday</li>
<li>Reprice or renegotiate the six sub-10% margin products</li></ul></div>
<div class="box"><b>Long-term (1–6 months)</b><ul><li>Footfall recovery plan for the five weakest stores</li>
<li>Loyalty/CRM programme to convert new and deal-seeking shoppers</li><li>Festive-season (Oct–Nov) stock and staffing plan</li>
<li>Monthly KPI review using the interactive dashboard</li></ul></div></div>
<p class="note">Weekend target: +15% means {inr(we)} → <b>{inr(target)}</b> per weekend day, about <b>{inr((target-we)*26)}</b> of extra revenue over the ~26 weekend days in a quarter.</p>
""", "Summary of findings"))

# 3 context, data, approach
pages.append(page(3, "Business context, KPIs and data", f"""
<div class="two">
<div><h3>Objectives</h3><ul><li>Increase weekend sales by <b>15%</b> in the next quarter</li>
<li>Improve product-level profitability by finding underperforming items</li><li>Make data-driven recommendations on discount strategy</li></ul>
<h3>Business questions</h3><ol><li>Which categories generate the most revenue and profit?</li><li>How do weekend sales compare with weekdays?</li>
<li>What is the impact of discounting on profit margin?</li><li>Which stores are underperforming, and why?</li><li>How can customers be segmented and targeted?</li></ol></div>
<div><h3>KPI definitions</h3><table><tr><th>KPI</th><th>Definition</th></tr>
<tr><td>Total sales</td><td>Qty × UnitPrice × (1 − Discount%)</td></tr><tr><td>Profit / margin</td><td>Sales − Qty × CostPerUnit; ÷ sales</td></tr>
<tr><td>Avg order value</td><td>Sales ÷ unique invoices</td></tr><tr><td>Weekly sales / store</td><td>Avg sales per store per week ({inr(k['weekly_store_sales'])})</td></tr>
<tr><td>Weekend ÷ weekday</td><td>Avg sales per weekend day ÷ per weekday</td></tr><tr><td>Discount impact</td><td>Margin at full price − margin when discounted ({k['discount_impact']:.1f} pts)</td></tr></table></div></div>
<h3>Data and cleaning</h3>
<table><tr><th>Item</th><th>Detail</th></tr>
<tr><td>Dataset</td><td>fashionwave_sales.csv: {QUALITY['raw_rows']:,} order lines, {k['invoices']:,} invoices, 50 stores, 70 products, 3 categories, 1 Dec 2024 – 30 Nov 2026</td></tr>
<tr><td>Columns</td><td>InvoiceNo, Date, StoreID, ProductID, Category, Quantity, UnitPrice, Discount, CostPerUnit, CustomerType, PaymentMode</td></tr>
<tr><td>Missing values</td><td>Discount: {QUALITY['missing_discount']} blanks → treated as 0% (no discount recorded). CustomerType: {QUALITY['missing_customer']} blanks → labelled "Unknown"</td></tr>
<tr><td>Duplicates</td><td>{QUALITY['duplicates']} duplicate rows found</td></tr>
<tr><td>Policy check</td><td>{QUALITY['policy_breaches']:,} lines with discount above 30% kept in the analysis and flagged as breaches</td></tr>
<tr><td>Derived fields</td><td>Revenue, Cost, Profit, Month, Day name, Weekday/Weekend, Discount band, Customer segment</td></tr></table>
<h3>Assumptions</h3><ul class="small"><li>The dataset is synthetic, created for this case study; no external data is used.</li>
<li>Weekend = Saturday and Sunday. Festive periods (Diwali in Oct–Nov, Christmas/New Year, end-of-season sales in Jan and Jul) lift sales.</li>
<li>Discount is a percentage of the unit price; cost per unit does not change with discount.</li>
<li>Tools: Python (pandas, Plotly) in Google Colab; interactive dashboard built with Plotly Dash and deployed on Render.</li></ul>
""", "Business context"))

# 4 EDA
pages.append(page(4, "Exploratory analysis: summary and trends", f"""
<table><tr><th>Field (per order line)</th><th>Mean</th><th>Median</th><th>Std dev</th><th>Min</th><th>Max</th></tr>{stats_rows}</table>
<p class="small muted">Profit per line ranges into negative values: these are deep-discount lines where the price falls below cost.</p>
{fig_html(f_month, 680, 290)}
<div class="three">
<div class="box"><b>Seasonality.</b> Oct–Nov (Diwali) average daily sales are <b>{fest_lift:.0f}% higher</b> than the rest of the year; October 2026 was the peak month ({inr(m.set_index('Month').loc['2026-10-01','Revenue'])}). February is the weakest month.</div>
<div class="box"><b>Growth.</b> Year 2 (Dec 2025 – Nov 2026) sales were <b>{yoy:+.1f}%</b> vs year 1 ({inr(y2.Revenue.sum())} vs {inr(y1.Revenue.sum())}) with a flat {100*y2.Profit.sum()/y2.Revenue.sum():.1f}% margin.</div>
<div class="box"><b>Payment shift.</b> Digital payments grew from {pay.loc[2024,'Digital']:.0f}% of orders (Dec 2024) to <b>{pay.loc[2026,'Digital']:.0f}%</b> in 2026, while cash fell from {pay.loc[2024,'Cash']:.0f}% to {pay.loc[2026,'Cash']:.0f}%.</div>
</div>
<p class="note"><b>Anomalies to note:</b> {QUALITY['policy_breaches']:,} lines above the 30% discount cap; six products with margins under 10%; five stores with half the usual footfall; weekends selling slightly <i>less</i> per day than weekdays.</p>
""", "Exploratory data analysis"))

# 5 categories
cc = c.set_index("Category")
pages.append(page(5, "Q1 · Which categories generate the most revenue and profit?", f"""
<div class="two">{fig_html(f_cat, 330, 280)}{fig_html(f_catm, 330, 280, legend=False)}</div>
<table><tr><th>Category</th><th>Sales</th><th>Share of sales</th><th>Profit</th><th>Share of profit</th><th>Margin</th><th>Units</th></tr>
{"".join(f"<tr><td>{i}</td><td>{inr(r.Revenue)}</td><td>{100*r.Revenue/c.Revenue.sum():.1f}%</td><td>{inr(r.Profit)}</td><td>{100*r.Profit/c.Profit.sum():.1f}%</td><td>{r['Margin %']:.1f}%</td><td>{int(r.Units):,}</td></tr>" for i, r in cc.iterrows())}</table>
<div class="two">
<div><h3>Insights</h3><ul>
<li><b>Clothing is the engine</b>: {100*cc.loc['Clothing','Revenue']/c.Revenue.sum():.0f}% of sales and {100*cc.loc['Clothing','Profit']/c.Profit.sum():.0f}% of profit.</li>
<li><b>Accessories punch above their weight</b>: {100*cc.loc['Accessories','Revenue']/c.Revenue.sum():.0f}% of sales but {100*cc.loc['Accessories','Profit']/c.Profit.sum():.0f}% of profit at {cc.loc['Accessories','Margin %']:.0f}% margin, making them ideal add-on items.</li>
<li><b>Shoes are the weak link</b>: {100*cc.loc['Shoes','Revenue']/c.Revenue.sum():.0f}% of sales but only {100*cc.loc['Shoes','Profit']/c.Profit.sum():.0f}% of profit, as high costs leave little room for discounting.</li></ul></div>
<div><h3>Underperforming products (margin under 10%)</h3><table><tr><th>Product</th><th>Category</th><th>Sales</th><th>Units</th><th>Margin</th></tr>{weak_rows}</table>
<p class="small muted">P1027 is a strong seller ({inr(weak.iloc[0].R)}) earning almost nothing, so it should be repriced or its cost renegotiated rather than dropped.</p></div></div>
""", "Q1 · Categories &amp; products"))

# 6 weekend
pages.append(page(6, "Q2 · How do weekend sales compare to weekdays?", f"""
<div class="kpis small">{kpi("Avg weekday sales / day", inr(wd))}{kpi("Avg weekend sales / day", inr(we), f"target +15% = {inr(target)}")}
{kpi("Weekend ÷ weekday", f"{k['wk_ratio']:.2f}×", "", "bad")}{kpi("Weekend discount", pct(g.loc['Weekend','Disc']), f"weekday {pct(g.loc['Weekday','Disc'])}")}</div>
<div class="two">{fig_html(f_dow, 330, 290)}{fig_html(f_mix, 330, 290)}</div>
<table><tr><th>Measure</th><th>Weekday</th><th>Weekend</th><th>What it means</th></tr>
<tr><td>Avg sales per day</td><td>{inr(wd)}</td><td>{inr(we)}</td><td>No weekend lift; Saturday and Sunday are on par with Tuesday</td></tr>
<tr><td>Avg discount</td><td>{pct(g.loc['Weekday','Disc'])}</td><td>{pct(g.loc['Weekend','Disc'])}</td><td>Heavier weekend markdowns</td></tr>
<tr><td>Profit margin</td><td>{pct(g.loc['Weekday','m'])}</td><td>{pct(g.loc['Weekend','m'])}</td><td>Markdowns cost margin</td></tr>
<tr><td>Avg order value</td><td>{inr(g.loc['Weekday','aov'])}</td><td>{inr(g.loc['Weekend','aov'])}</td><td>Smaller weekend baskets</td></tr>
<tr><td>Returning customers</td><td>{ret_share.loc['Weekday','Returning']:.0f}%</td><td>{ret_share.loc['Weekend','Returning']:.0f}%</td><td>Loyal shoppers are not coming in at weekends</td></tr></table>
<h3>Pattern</h3><p>Weekend shoppers are more often <b>new customers</b>, who spend less and wait for deals. FashionWave responds with deeper
discounts, but the discounts are not bringing in more people: weekend sales stay flat and margin drops. The opportunity is to bring
<b>loyal, higher-spending customers</b> back at weekends, rather than discounting harder for occasional shoppers.</p>
<div class="two">
<div class="box green"><b>What +15% means.</b> Average weekend sales must rise from {inr(we)} to <b>{inr(target)}</b> per day, about
<b>{inr((target-we)*26)}</b> of extra revenue over the ~26 weekend days next quarter (≈{inr((target-we)*26/50)} per store).</div>
<div class="box"><b>How to get there.</b> If weekends matched the weekday mix of returning customers ({ret_share.loc['Weekday','Returning']:.0f}%),
at their higher order value ({inr(ct.loc['Returning','aov'])} vs {inr(ct.loc['New','aov'])}), weekend order value alone would rise about
{100*((ret_share.loc['Weekday','Returning']*ct.loc['Returning','aov']+ret_share.loc['Weekday','New']*ct.loc['New','aov'])/(ret_share.loc['Weekend','Returning']*ct.loc['Returning','aov']+ret_share.loc['Weekend','New']*ct.loc['New','aov'])-1):.0f}%. The rest comes from more visits and bundles.</div></div>
""", "Q2 · Weekend vs weekday"))

# 7 discounts
pages.append(page(7, "Q3 · What is the impact of discounting on profit margin?", f"""
<div class="two">{fig_html(f_band, 330, 290, legend=False)}{fig_html(f_bandc, 330, 290)}</div>
<div class="two">
<div><table><tr><th>Discount level</th><th>Margin</th><th>Share of sales</th><th>Units / line</th></tr>{band_rows}</table>
<p class="small muted">{100-bm.loc['No discount','Share %']:.0f}% of sales are discounted. Total discount given: {inr((d.GrossSales-d.Revenue).sum())}.</p></div>
<div><h3>Insights</h3><ul>
<li>Every step up in discount removes <b>5–10 margin points</b>, while units per line rise only from {bm.loc['No discount','Units per line']:.2f} to {bm.loc['21-30%','Units per line']:.2f}.</li>
<li>Discounted sales earn <b>{k['discount_impact']:.1f} points less margin</b> than full-price sales.</li>
<li><b>Shoes</b> drop to {cbm.loc['Shoes','21-30%']:.0f}% margin at 21–30% off and <b>lose money</b> above 30% ({cbm.loc['Shoes','>30% (breach)']:.1f}%). <b>Accessories</b> stay above {cbm.loc['Accessories','21-30%']:.0f}% even at 21–30%.</li>
<li><b>{len(br):,} policy breaches</b> (above 30%): {inr(br.Revenue.sum())} of sales for only {inr(br.Profit.sum())} profit. Sold at 20% off instead, the same items would have earned about <b>{inr(br20)}</b>.</li></ul></div></div>
<div class="box green"><b>Conclusion:</b> discounting at FashionWave mainly gives away margin rather than creating demand. Discounts should be
smaller, category-specific and targeted, not applied across the board.</div>
""", "Q3 · Discount impact"))

# 8 stores
pages.append(page(8, "Q4 · Which stores are underperforming, and why?", f"""
{fig_html(f_store, 680, 270)}
<div class="two">
<div><table class="nowrap"><tr><th>Store</th><th>Sales</th><th>Orders</th><th>AOV</th><th>Disc.</th><th>Margin</th><th>Cash</th></tr>{store_rows}
<tr class="avg"><td>Chain avg</td><td>{inr(avg.R)}</td><td>{avg.I:,.0f}</td><td>{inr(avg.AOV)}</td><td>{avg.Disc:.1f}%</td><td>{avg['Margin %']:.1f}%</td><td>{avg['Cash %']:.0f}%</td></tr></table></div>
{fig_html(f_sdisc, 330, 250)}</div>
<h3>Why these stores struggle</h3><ul>
<li><b>Footfall, not basket size:</b> they process about <b>half the orders</b> of an average store ({low5.I.mean():,.0f} vs {avg.I:,.0f}), but their average order value is normal ({inr(low5.AOV.mean())} vs {inr(avg.AOV)}).</li>
<li><b>Discount dependence:</b> average discount of {low5.Disc.mean():.1f}% vs {avg.Disc:.1f}% chain-wide, which cuts margin to about {low5['Margin %'].mean():.0f}%. The extra discounts are not bringing in more customers.</li>
<li><b>Cash-heavy:</b> {low5['Cash %'].mean():.0f}% cash payments vs {avg['Cash %']:.0f}%, which suggests a smaller, less digitally engaged catchment that loyalty and app campaigns are not reaching.</li>
<li>Likely causes to check on the ground: location and visibility, local competition, staffing and opening hours, and range fit for the area.</li></ul>
""", "Q4 · Store performance"))

# 9 customers
pages.append(page(9, "Q5 · Customer segments and targeted strategies", f"""
<div class="two">{fig_html(f_seg, 330, 290, legend=False)}{fig_html(f_segmix, 330, 290)}</div>
<table class="seg"><tr><th>Segment</th><th>Share of orders</th><th>Share of sales</th><th>AOV</th><th>Margin</th><th>Strategy</th></tr>{seg_rows}</table>
<h3>Segmentation approach</h3><ul>
<li>Segments use two behaviours in the data: <b>customer type</b> (new vs returning) and <b>purchase behaviour</b> (order value and discount used). Each invoice gets exactly one segment.</li>
<li><b>Loyal high-value</b> customers are only {sg.set_index('seg').loc['Loyal high-value','Ord %']:.0f}% of orders but <b>{sg.set_index('seg').loc['Loyal high-value','Rev %']:.0f}% of sales</b>, the most valuable group to bring in at weekends.</li>
<li><b>Deal seekers</b> earn the lowest margin ({sg.set_index('seg').loc['Deal seekers','Margin %']:.0f}%) and make up a larger share of weekend orders than weekday orders.</li>
<li>Next step: with a customer ID, extend this to a full <b>RFM model</b> (recency, frequency, monetary value) to track individual customers over time.</li></ul>
""", "Q5 · Customer segmentation"))

# 10 recommendations
pages.append(page(10, "Recommendations and action plan", f"""
<div class="two">
<div class="box green"><b>Quick wins (0–4 weeks)</b><ol class="small">
<li><b>Hard-stop the 30% cap</b> in the POS system; manager approval above 20%. Recovers ~{inr(br20-br.Profit.sum())} profit on breach sales.</li>
<li><b>Cap Shoes discounts at 15%</b>; Shoes lose money beyond 30%.</li>
<li><b>Weekend bundles, not markdowns:</b> "outfit + accessory" bundles use Accessories' 57% margin to grow baskets.</li>
<li><b>Double loyalty points on Sat–Sun</b> and a Friday-evening WhatsApp/SMS to returning customers.</li>
<li><b>Reprice P1027, P1067, P1055</b> (and three others under 10% margin), or renegotiate their cost.</li></ol></div>
<div class="box"><b>Long-term (1–6 months)</b><ol class="small">
<li><b>Footfall plan for S07, S13, S22, S36, S44:</b> local marketing, store audit and range review; reduce discount reliance; review after two quarters.</li>
<li><b>Loyalty and CRM programme</b> to turn new and deal-seeking shoppers into returning customers (who are worth +24% per order).</li>
<li><b>Festive playbook:</b> plan Oct–Nov stock, staff and weekend events, when sales run 24% above normal.</li>
<li><b>Digital push:</b> UPI cashback instead of price cuts, especially in cash-heavy stores.</li>
<li><b>Test before rollout:</b> pilot weekend offers in 5–10 stores and compare them with control stores on the dashboard.</li></ol></div></div>
<h3>Suggested discount strategy</h3>
<table><tr><th>Category</th><th>Normal max</th><th>Margin at that level</th><th>Use discounts for</th></tr>
<tr><td>Accessories</td><td>25%</td><td>{cbm.loc['Accessories','21-30%']:.0f}%+</td><td>Bundles and add-ons that grow the basket</td></tr>
<tr><td>Clothing</td><td>20%</td><td>{cbm.loc['Clothing','11-20%']:.0f}%+</td><td>End-of-season clearance (Jan, Jul) and slow-moving lines</td></tr>
<tr><td>Shoes</td><td>15%</td><td>~{cbm.loc['Shoes','11-20%']:.0f}%</td><td>Loyalty rewards only; no deep markdowns</td></tr></table>
<h3>How success will be measured (next quarter)</h3>
<table><tr><th>KPI</th><th>Now</th><th>Target</th></tr>
<tr><td>Avg weekend sales per day</td><td>{inr(we)}</td><td>{inr(target)} (+15%)</td></tr>
<tr><td>Weekend ÷ weekday ratio</td><td>{k['wk_ratio']:.2f}×</td><td>≥ 1.13×</td></tr>
<tr><td>Weekend avg discount</td><td>{pct(g.loc['Weekend','Disc'])}</td><td>≤ 10%</td></tr>
<tr><td>Returning share of weekend orders</td><td>{ret_share.loc['Weekend','Returning']:.0f}%</td><td>60%</td></tr>
<tr><td>Discounts above 30%</td><td>{len(br):,} lines</td><td>0</td></tr>
<tr><td>Orders per weak store (S07, S13, S22, S36, S44)</td><td>~{low5.I.mean()/8:,.0f} per store per quarter</td><td>+20%</td></tr></table>
<div class="box"><b>Interactive dashboard</b>: <a href="{LINK}">case-studies.onrender.com/fashionwave</a><br>
<span class="small">Eight pages (Overview, Categories &amp; products, Weekend vs weekday, Discount impact, Store performance, Customer segments,
Dataset, Data &amp; assumptions) with date, store and category filters. Clicking any chart element filters every page, and Reset all clears the filters.
Use it to track these KPIs every month and to compare pilot stores against control stores.</span></div>
""", "Action plan"))

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>FashionWave sales analysis report</title>
<style>{css}</style><script>{plotly_js}</script></head><body>{''.join(pages)}</body></html>"""
(OUT / "report.html").write_text(html)

async def to_pdf():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto(f"file://{OUT/'report.html'}"); await pg.wait_for_timeout(4000)
        await pg.pdf(path=str(OUT / "FashionWave_Sales_Analysis_Report.pdf"), format="A4", print_background=True,
                     margin=dict(top="0", bottom="0", left="0", right="0"))
        await b.close()
asyncio.run(to_pdf())
print("done")
