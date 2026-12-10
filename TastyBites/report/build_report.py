"""Build the TastyBites pricing & profitability PDF report. Run from the repo root."""
import sys, base64, asyncio
from pathlib import Path
from itertools import combinations
from collections import Counter
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np, pandas as pd
import plotly, plotly.express as px
from TastyBites.data import DF as d, QUALITY, kpis, by_product, MAX_DATE, BANDS
from TastyBites.helpers import sensitivity_table
from common.ui import inr

OUT = Path(__file__).parent
LINK = "https://case-studies.onrender.com/tastybites"
REPO = "https://github.com/KVAlwaysLearning/case-studies/tree/main/TastyBites"
TITLE = "Which products make money, and how should we price them? · TastyBites pricing & profitability report"
CREDITS = (f'Dashboard: <a href="{LINK}">case-studies.onrender.com/tastybites</a><span class="sep">|</span>KV'
           f'<span class="sep">|</span>GitHub: <a href="{REPO}">KVAlwaysLearning / case-studies / TastyBites</a>')
INK, MUTED = "#1F2A24", "#5F6B64"
PALETTE = ["#0F7A3D", "#7CC08F", "#C9A227", "#2F6F8F", "#B5523B", "#8E9A93"]
CAT = {"Beverages": "#2F6F8F", "Snacks": "#C9A227", "Meals": "#0F7A3D"}
QUAD = {"Stars": "#0F7A3D", "Hidden gems": "#2F6F8F", "Volume traps": "#B5523B", "Underperformers": "#C9A227"}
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


k = kpis(d); p = by_product(d); P = p.set_index("ProductName")
c = d.groupby("Category").agg(Revenue=("Revenue", "sum"), Profit=("Profit", "sum"), Units=("Quantity", "sum"),
                              Disc=("Discount", "mean"), DG=("DiscountGiven", "sum")).reset_index()
c["Margin %"] = 100 * c.Profit / c.Revenue; C = c.set_index("Category")
q = p.groupby("Quadrant").agg(Units=("Units", "sum"), Profit=("Profit", "sum"), n=("ProductName", "size"))
q["u%"] = 100 * q.Units / q.Units.sum(); q["p%"] = 100 * q.Profit / q.Profit.sum()
traps = p[p.Quadrant == "Volume traps"].sort_values("Units", ascending=False)
sens = sensitivity_table(); S = sens.set_index("ProductName")
rev_items = sens[sens["Price change %"] > 0.5].sort_values("Volume vs trend %")
from TastyBites.data import price_test as _pt
price_base = _pt()['Baseline growth %'].iloc[0]
last12 = d[d.Day > pd.Timestamp(MAX_DATE) - pd.DateOffset(months=12)]; P12 = by_product(last12).set_index("ProductName")
ovm = 100 * P12.Profit.sum() / P12.Revenue.sum()
cands = [n for n in sens[sens.Sensitivity == "Low sensitivity"].ProductName if P12.loc[n, "Margin %"] < ovm]

def whatif(names, pct):
    tot = 0
    for n in names:
        r = P12.loc[n]; e = float(S.loc[n, "Elasticity used"])
        u, pr, cost = r.Units, r.Revenue / r.Units, (r.Revenue - r.Profit) / r.Units
        tot += u * (1 + e * pct) * (pr * (1 + pct) - cost) - r.Profit
    return tot
gain5, gain8 = whatif(cands, .05), whatif(cands, .08)
b = d.groupby("DiscountBand").agg(R=("Revenue", "sum"), P=("Profit", "sum"), L=("Revenue", "size"), U=("Quantity", "sum")).reindex(BANDS).reset_index()
b["Margin %"] = 100 * b.P / b.R; b["Share %"] = 100 * b.R / b.R.sum(); b["Units/line"] = b.U / b.L; B = b.set_index("DiscountBand")
cb = d.groupby(["Category", "DiscountBand"]).agg(R=("Revenue", "sum"), P=("Profit", "sum")).reset_index()
cb["Margin %"] = 100 * cb.P / cb.R; CB = cb.pivot(index="Category", columns="DiscountBand", values="Margin %")
br = d[d.PolicyBreach]
cap = d.copy(); mask = (cap.Discount > 15) & ((cap.Category == "Meals") | (cap.Quadrant == "Volume traps"))
newrev = np.where(mask, cap.GrossSales * 0.85, cap.Revenue); newrev = np.where(cap.Discount > 25, np.minimum(newrev, cap.GrossSales * 0.75), newrev)
cap_gain = (newrev - cap.Revenue).sum() / 2
o = d.groupby("OrderID").agg(n=("ProductName", "nunique"), R=("Revenue", "sum"))
single = 100 * (o.n == 1).mean(); aov1, aov2 = o[o.n == 1].R.mean(), o[o.n > 1].R.mean()
baskets = d.groupby("OrderID")["ProductName"].apply(lambda s: sorted(set(s)))
pairs = Counter(pp for bk in baskets if len(bk) > 1 for pp in combinations(bk, 2)).most_common(8)
y1 = d[d.Day < "2025-12-01"]; yoy = 100 * (last12.Revenue.sum() / y1.Revenue.sum() - 1)
mm = d.groupby(d.Month.dt.month).Revenue.sum(); fest = 100 * (mm[[10, 11]].mean() / mm.drop([10, 11]).mean() - 1)
wk = d.groupby("DayType").agg(R=("Revenue", "sum"), days=("Day", "nunique")); wk["pd"] = wk.R / wk.days

# ---- charts ----
m = d.groupby("Month")[["Revenue", "Profit"]].sum().reset_index()
f_month = px.line(m, x="Month", y=["Revenue", "Profit"], markers=True, title="Monthly revenue and profit")
f_month.update_yaxes(title=None, tickprefix="₹"); f_month.update_xaxes(title=None)
cl = c.melt(id_vars="Category", value_vars=["Revenue", "Profit"], var_name="Measure")
f_cat = px.bar(cl, x="Category", y="value", color="Measure", barmode="group", text_auto=".3s", title="Revenue and profit by category")
f_cat.update_yaxes(title=None, tickprefix="₹"); f_cat.update_xaxes(title=None)
top = p.sort_values("Profit").tail(12)
f_top = px.bar(top, x="Profit", y="ProductName", orientation="h", color="Category", color_discrete_map=CAT, text_auto=".3s", title="Top 12 products by profit")
f_top.update_xaxes(title=None, tickprefix="₹"); f_top.update_yaxes(title=None, tickfont=dict(size=10), categoryorder="total ascending")
topr = p.sort_values("Revenue").tail(12)
f_rev = px.bar(topr, x="Revenue", y="ProductName", orientation="h", color="Category", color_discrete_map=CAT, text_auto=".3s", title="Top 12 products by revenue")
f_rev.update_xaxes(title=None, tickprefix="₹"); f_rev.update_yaxes(title=None, tickfont=dict(size=10), categoryorder="total ascending")
f_mat = px.scatter(p, x="Units", y="Margin %", size="Profit", color="Quadrant", color_discrete_map=QUAD, size_max=30,
                   text=p.ProductName.where(p.Quadrant == "Volume traps", ""), title="Product matrix: units sold vs margin (bubble = profit)")
f_mat.update_traces(textposition="middle left", textfont_size=9)
f_mat.add_hline(y=k["margin"], line_dash="dot", line_color=MUTED); f_mat.add_vline(x=p.Units.median(), line_dash="dot", line_color=MUTED)
f_mat.update_xaxes(title="Units sold"); f_mat.update_yaxes(title="Margin", ticksuffix="%")
f_band = px.bar(b, x="DiscountBand", y="Margin %", text_auto=".1f", title="Profit margin by discount level"); f_band.update_traces(marker_color="#0F7A3D")
f_band.update_yaxes(title=None, ticksuffix="%"); f_band.update_xaxes(title=None, tickfont=dict(size=9))
cbl = cb.copy(); cbl["DiscountBand"] = pd.Categorical(cbl.DiscountBand, BANDS, ordered=True); cbl = cbl.sort_values("DiscountBand"); cbl["DiscountBand"] = cbl.DiscountBand.astype(str)
f_bandc = px.line(cbl, x="DiscountBand", y="Margin %", color="Category", markers=True, color_discrete_map=CAT, title="Margin by discount level and category")
f_bandc.add_hline(y=0, line_dash="dot", line_color="#B5523B"); f_bandc.update_yaxes(title=None, ticksuffix="%"); f_bandc.update_xaxes(title=None, tickfont=dict(size=9))
s14 = p.sort_values("Units share %").tail(12)
lg = s14.melt(id_vars="ProductName", value_vars=["Units share %", "Profit share %"], var_name="Measure")
f_gap = px.bar(lg, x="value", y="ProductName", color="Measure", barmode="group", orientation="h",
               color_discrete_map={"Units share %": "#2F6F8F", "Profit share %": "#0F7A3D"}, title="Share of units vs share of profit (top 12 sellers)")
f_gap.update_xaxes(title=None, ticksuffix="%"); f_gap.update_yaxes(title=None, tickfont=dict(size=10))
rv = rev_items.copy(); rv["Label"] = rv.ProductName.where(rv.Sensitivity == "Price-sensitive", "")
f_test = px.scatter(rv, x="Price change %", y="Volume vs trend %", color="Sensitivity", text="Label",
                    color_discrete_map={"Price-sensitive": "#B5523B", "Low sensitivity": "#0F7A3D"}, title="Dec 2025 price revision: price vs volume change")
f_test.update_traces(textposition="bottom center", textfont_size=8, marker_size=10)
f_test.add_hline(y=0, line_dash="dot", line_color=MUTED); f_test.update_xaxes(title="Price change", ticksuffix="%", range=[5, 11.5])
f_test.update_yaxes(title="Volume vs trend", ticksuffix="%")
dr = sens.dropna(subset=["Discount uplift %"]).sort_values("Discount uplift %").tail(14)
f_dr = px.bar(dr, x="Discount uplift %", y="ProductName", orientation="h", color="Sensitivity",
              color_discrete_map={"Price-sensitive": "#B5523B", "Low sensitivity": "#0F7A3D"}, title="Extra units per line at 15%+ discount (top 14)")
f_dr.update_xaxes(title=None, ticksuffix="%"); f_dr.update_yaxes(title=None, tickfont=dict(size=9), categoryorder="total ascending")
bs = o.assign(Basket=o.n.clip(upper=4).map({1: "1 item", 2: "2 items", 3: "3 items", 4: "4+ items"})).groupby("Basket").R.mean().reset_index()
f_bask = px.bar(bs, x="Basket", y="R", text_auto=".0f", title="Average order value by basket size"); f_bask.update_traces(marker_color="#0F7A3D")
f_bask.update_yaxes(title=None, tickprefix="₹"); f_bask.update_xaxes(title=None)
pr = pd.DataFrame([{"Pair": f"{a} + {bb}", "Orders": n} for (a, bb), n in pairs]).sort_values("Orders")
f_pairs = px.bar(pr, x="Orders", y="Pair", orientation="h", text_auto=",", title="Most frequent product pairs"); f_pairs.update_traces(marker_color="#2F6F8F")
f_pairs.update_xaxes(title=None); f_pairs.update_yaxes(title=None, tickfont=dict(size=9))

def bundle_rows():
    sug = [("Veg Burger", ["French Fries", "Iced Tea"], "Burger meal with Iced Tea instead of Cola"),
           ("Chicken Biryani", ["Mango Lassi"], "Biryani + Lassi combo"),
           ("Margherita Pizza", ["Garlic Bread", "Virgin Mojito"], "Pizza night box"),
           ("French Fries", ["Cold Coffee"], "Fries + Cold Coffee snack deal"),
           ("Samosa (2 pc)", ["Masala Chai"], "Chai-time combo"), ("Veg Thali", ["Chocolate Brownie"], "Thali + dessert")]
    out = ""
    for a, adds, label in sug:
        items = [a] + adds
        price = sum(P.loc[i, "Revenue"] / P.loc[i, "Units"] / (1 - P.loc[i, "AvgDiscount"] / 100) for i in items)
        cost = sum((P.loc[i, "Revenue"] - P.loc[i, "Profit"]) / P.loc[i, "Units"] for i in items)
        bp = price * 0.9
        out += f"<tr><td><b>{label}</b><br><span class='muted'>{' + '.join(items)}</span></td><td>₹{price:,.0f}</td><td>₹{bp:,.0f}</td><td class='bad'>{P.loc[a, 'Margin %']:.0f}%</td><td><b>{100*(bp-cost)/bp:.0f}%</b></td></tr>"
    return out

cat_rows = "".join(f"<tr><td>{i}</td><td>{inr(r.Revenue)}</td><td>{100*r.Revenue/c.Revenue.sum():.0f}%</td><td>{inr(r.Profit)}</td><td>{100*r.Profit/c.Profit.sum():.0f}%</td><td>{r['Margin %']:.1f}%</td><td>{int(r.Units):,}</td><td>{r.Disc:.1f}%</td></tr>" for i, r in C.iterrows())
desc = d[["Quantity", "UnitPrice", "CostPerUnit", "Discount", "Revenue", "Profit"]].describe().T
stats_rows = "".join(f"<tr><td>{i}</td><td>{r['mean']:,.1f}</td><td>{r['50%']:,.1f}</td><td>{r['std']:,.1f}</td><td>{r['min']:,.1f}</td><td>{r['max']:,.1f}</td></tr>" for i, r in desc.iterrows())
trap_rows = "".join(f"<tr><td>{r.ProductName}</td><td>{r['Units share %']:.1f}%</td><td>{r['Profit share %']:.1f}%</td><td class='bad'>{r['Margin %']:.1f}%</td><td>{r.AvgDiscount:.1f}%</td><td>{inr(r.DiscountGiven)}</td></tr>" for _, r in traps.iterrows())
lost = p.sort_values("DiscountGiven", ascending=False).head(6)
lost_rows = "".join(f"<tr><td>{r.ProductName}</td><td>{inr(r.DiscountGiven)}</td><td>{r.AvgDiscount:.1f}%</td><td>{r['Margin %']:.0f}%</td></tr>" for _, r in lost.iterrows())
band_rows = "".join(f"<tr><td>{i}</td><td>{r['Margin %']:.1f}%</td><td>{r['Share %']:.1f}%</td><td>{r['Units/line']:.2f}</td></tr>" for i, r in B.iterrows())
price_rec = ""
for n in cands:
    price_rec += f"<tr><td>{n}</td><td>{P12.loc[n, 'Margin %']:.0f}%</td><td>{S.loc[n, 'Evidence']}</td><td>+5% to +8%</td></tr>"
for n in ["Veg Burger", "Samosa (2 pc)", "French Fries", "Cola (Can)"]:
    price_rec += f"<tr><td>{n}</td><td>{P12.loc[n, 'Margin %']:.0f}%</td><td>{S.loc[n, 'Evidence']}</td><td class='bad'>Hold price; cut discount / bundle</td></tr>"

shot = base64.b64encode((OUT / "dash_overview.png").read_bytes()).decode()
plotly_js = (Path(plotly.__file__).parent / "package_data" / "plotly.min.js").read_text()
css = (OUT / "report.css").read_text()

def page(n, kicker, title, body):
    return f"""<section class="page"><header class="ph"><span class="topic">{kicker}</span><span class="hco">TastyBites</span></header>
    <h2>{title}</h2>{body}<div class="credits">{CREDITS}</div>
    <footer class="pf"><span class="ftitle">{TITLE}</span><span class="pnum">{n}<span class="ptot"> / 10</span></span></footer></section>"""

def kpi(label, val, note="", tone=""):
    return f'<div class="kpi {tone}"><div class="kl">{label}</div><div class="kv">{val}</div><div class="kn">{note}</div></div>'

vt = q.loc["Volume traps"]
pages = [f"""<section class="page cover">
  <div class="band"><div class="cover-top"><div class="logo">TB</div><div><div class="cbrand">TastyBites</div><div class="muted">Food delivery app · multiple cities</div></div></div>
    <h1>Which products make money,<br>and how should we price them?</h1>
    <p class="lead">Product pricing and profitability analysis: revenue and profit by product, discount impact, high-selling
    low-profit items, price sensitivity and bundling, from two years of orders (Dec 2024 – Nov 2026).</p></div>
  <div class="cover-body">
    <div class="kpis">{kpi("Revenue", inr(k['revenue']), f"{k['orders']:,} orders")}{kpi("Profit margin", f"{k['margin']:.1f}%", inr(k['profit']) + " profit")}
    {kpi("Lost to discounts", inr(k['discount_given']), f"{100*k['discount_given']/k['profit']:.0f}% of profit", "bad")}{kpi("Volume traps", f"{vt['u%']:.0f}% of units", f"but {vt['p%']:.0f}% of profit", "bad")}</div>
    <img class="shot" src="data:image/png;base64,{shot}">
    <div class="caption">Interactive dashboard (TastyBites overview). Eight dashboards with filters, click-to-filter and a pricing what-if tool.</div>
    <div class="prep">
      <div><span class="pl">Prepared by</span><span class="pvv">KV</span></div>
      <div><span class="pl">Interactive dashboard</span><a href="{LINK}">case-studies.onrender.com/tastybites</a></div>
      <div><span class="pl">GitHub</span><a href="{REPO}">KVAlwaysLearning / case-studies / TastyBites</a></div>
      <div><span class="pl">Report date</span><span class="pvv">December 2026</span></div>
    </div>
  </div></section>"""]

pages.append(page(2, "Summary of findings", "Executive summary", f"""
<div class="box"><b>The problem.</b> TastyBites earns <b>{inr(k['profit'])}</b> profit on <b>{inr(k['revenue'])}</b> revenue
(<b>{k['margin']:.1f}%</b> margin), but several best-sellers earn very little. Management wants to know which products drive profit,
what discounts cost, and how to price and promote the menu without losing customers.</div>
<h3>Key findings</h3><ol class="findings">
<li><b>Beverages are the profit engine:</b> {C.loc['Beverages','Margin %']:.0f}% margin vs {C.loc['Meals','Margin %']:.0f}% for Meals. Meals bring the most revenue ({100*C.loc['Meals','Revenue']/c.Revenue.sum():.0f}%) but only {100*C.loc['Meals','Profit']/c.Profit.sum():.0f}% of profit.</li>
<li><b>Top profit makers</b> are Cold Coffee, Garlic Bread, Masala Chai and Chocolate Brownie, all with 60%+ margins.</li>
<li><b>Volume traps:</b> {', '.join(traps.ProductName.head(5))} and Veg Biryani make up {vt['u%']:.0f}% of units sold but only {vt['p%']:.0f}% of profit. Chicken Biryani is the #1 revenue item at just {P.loc['Chicken Biryani','Margin %']:.0f}% margin; Veg Burger earns {P.loc['Veg Burger','Margin %']:.0f}%.</li>
<li><b>Discounts cost {inr(k['discount_given'])}</b> ({100*k['discount_given']/k['profit']:.0f}% of profit). Margin falls from {B.loc['No discount','Margin %']:.0f}% at full price to {B.loc['21–25%','Margin %']:.0f}% at 21–25% off, and {len(br):,} lines broke the 25% policy limit.</li>
<li><b>Price rises work on most items:</b> 8 of 11 items repriced by 6–10% in Dec 2025 kept their volume (within 3% of trend). Veg Burger (−21%), Samosa (−11%) and Hakka Noodles (−8%) are price-sensitive.</li>
<li><b>Baskets are small:</b> {single:.0f}% of orders have one item (AOV {inr(aov1)}), against {inr(aov2)} for multi-item orders, which leaves plenty of room for bundles.</li></ol>
<h3>Top recommendations</h3><div class="two">
<div class="box green"><b>Quick wins (0–4 weeks)</b><ul><li>Enforce the 25% cap; cap Meals and volume traps at 15% off</li>
<li>Promote high-margin beverages and desserts as add-ons</li><li>Replace deep discounts on burgers, fries and biryani with bundles</li>
<li>Raise prices 5–8% on {len(cands)} low-sensitivity, below-average-margin items</li></ul></div>
<div class="box"><b>Long-term (1–6 months)</b><ul><li>Renegotiate costs or redesign recipes for Veg Burger, French Fries and Chicken Biryani</li>
<li>Menu engineering: feature Stars and Hidden gems in the app</li><li>Personalised offers instead of blanket discounts</li>
<li>Test prices in a few cities before rolling out, and track results on the dashboard</li></ul></div></div>"""))

pages.append(page(3, "Business context", "Business context, KPIs and data", f"""
<div class="two"><div><h3>Objectives</h3><ul><li>Identify high-profit and low-profit products</li><li>Understand how discounts and promotions affect margins</li>
<li>Recommend pricing strategies to increase overall profitability</li></ul>
<h3>Business questions</h3><ol><li>Which products and categories generate the most revenue and profit?</li><li>How do discounts affect profitability by product and category?</li>
<li>Which products sell a lot but contribute little to profit?</li><li>Which products can take a price rise without losing volume?</li><li>Which promotions or bundles would improve profitability?</li></ol></div>
<div><h3>KPI definitions</h3><table><tr><th>KPI</th><th>Definition</th></tr>
<tr><td>Revenue per product</td><td>Qty × UnitPrice × (1 − Discount%)</td></tr><tr><td>Profit margin</td><td>(Revenue − Cost) ÷ Revenue</td></tr>
<tr><td>Units sold</td><td>Total quantity per product</td></tr><tr><td>Discount impact</td><td>Gross − net revenue = profit lost to discounts</td></tr>
<tr><td>Contribution to profit</td><td>Product profit ÷ total profit</td></tr><tr><td>Avg order value</td><td>Revenue ÷ unique orders ({inr(k['aov'])})</td></tr></table></div></div>
<h3>Data and cleaning</h3><table><tr><th>Item</th><th>Detail</th></tr>
<tr><td>Dataset</td><td>tastybites_orders.csv: {QUALITY['raw_rows']:,} order lines, {k['orders']:,} orders, 30 products, 3 categories, 1 Dec 2024 – 30 Nov 2026</td></tr>
<tr><td>Columns</td><td>OrderID, OrderDate, ProductID, ProductName, Category, Quantity, UnitPrice, CostPerUnit, Discount, CustomerType, PaymentMode</td></tr>
<tr><td>Inconsistent categories</td><td>{QUALITY['bad_category']} lines with labels such as {', '.join(f'"{x}"' for x in QUALITY['bad_category_labels'][:5])} → standardised to Beverages, Snacks, Meals</td></tr>
<tr><td>Missing values</td><td>Discount: {QUALITY['missing_discount']} blanks → treated as 0% (no discount recorded)</td></tr>
<tr><td>Policy check</td><td>{QUALITY['policy_breaches']:,} lines with discount above 25%, kept and flagged as breaches</td></tr>
<tr><td>Derived fields</td><td>Revenue, Cost, Profit, discount given, discount band, product group (Stars, Volume traps, Hidden gems, Underperformers), price-revision period</td></tr></table>
<h3>Assumptions</h3><ul class="small"><li>Synthetic dataset built for this case study; no external data is used. Profit = Revenue − Cost; delivery costs are not included.</li>
<li>Discounts can't exceed 25% (policy). Customers are sensitive to price changes above 10%, so suggested rises stay at or below 10%.</li>
<li>A menu price revision in Dec 2025 (+6% to +10% on 11 items) is used as a natural price test, comparing each item's volume with the trend of unchanged items.</li>
<li>Tools: Python (pandas, Plotly) in Google Colab; dashboards built with Plotly Dash and deployed on Render.</li></ul>"""))

pages.append(page(4, "Exploratory data analysis", "Exploratory analysis: summary and trends", f"""
<table><tr><th>Field (per order line)</th><th>Mean</th><th>Median</th><th>Std dev</th><th>Min</th><th>Max</th></tr>{stats_rows}</table>
<table><tr><th>Category</th><th>Revenue</th><th>Share</th><th>Profit</th><th>Share</th><th>Margin</th><th>Units</th><th>Avg disc.</th></tr>{cat_rows}</table>
<div class="two">{fh(f_month, 330, 260)}{fh(f_cat, 330, 260)}</div>
<div class="three"><div class="box"><b>Growth.</b> Revenue in the last 12 months was <b>{yoy:+.0f}%</b> higher than the year before, with margin steady at about 39%.</div>
<div class="box"><b>Seasonality.</b> October–November (festive season) run <b>{fest:.0f}%</b> above other months; beverages peak in summer and snacks in the monsoon.</div>
<div class="box"><b>Weekends.</b> A weekend day brings in {inr(wk.loc['Weekend','pd'])}, against {inr(wk.loc['Weekday','pd'])} on a weekday (+{100*(wk.loc['Weekend','pd']/wk.loc['Weekday','pd']-1):.0f}%).</div></div>
<p class="note"><b>Anomalies:</b> {QUALITY['bad_category']} inconsistent category labels; {len(br):,} discounts above the 25% cap; some lines are loss-making (deep discounts on thin-margin items).</p>"""))

pages.append(page(5, "Q1 · Revenue and profit", "Q1 · Which products and categories make the most?", f"""
<div class="two">{fh(f_rev, 330, 330)}{fh(f_top, 330, 330)}</div>
{fh(f_mat, 680, 320)}
<h3>Insights</h3><ul>
<li><b>Revenue and profit rank differently:</b> Chicken Biryani, French Fries and Cola are the top 3 revenue items but rank only 19th–26th of 30 for profit.</li>
<li><b>Most profitable:</b> Cold Coffee ({inr(P.loc['Cold Coffee','Profit'])}, {P.loc['Cold Coffee','Margin %']:.0f}% margin), Garlic Bread, Masala Chai and Chocolate Brownie.</li>
<li><b>Least profitable:</b> Veg Burger ({P.loc['Veg Burger','Margin %']:.1f}% margin), French Fries ({P.loc['French Fries','Margin %']:.1f}%) and Chicken Biryani ({P.loc['Chicken Biryani','Margin %']:.0f}%), where high ingredient costs leave little room for discounts.</li></ul>"""))

pages.append(page(6, "Q2 · Discount impact", "Q2 · How do discounts affect profitability?", f"""
<div class="kpis">{kpi("Profit lost to discounts", inr(k['discount_given']), f"{100*k['discount_given']/k['profit']:.0f}% of profit", "bad")}{kpi("Discounted share of revenue", f"{k['discounted_share']:.0f}%")}
{kpi("Margin before / after", f"{k['margin_before_discount']:.1f}% → {k['margin']:.1f}%")}{kpi("Breaches (>25%)", f"{len(br):,}", f"margin {100*br.Profit.sum()/br.Revenue.sum():.1f}%", "bad")}</div>
<div class="two">{fh(f_band, 330, 280, legend=False)}{fh(f_bandc, 330, 280)}</div>
<div class="two"><div><h3>By discount level</h3><table><tr><th>Discount</th><th>Margin</th><th>Share of revenue</th><th>Units / line</th></tr>{band_rows}</table></div>
<div><h3>Most discount money goes to</h3><table><tr><th>Product</th><th>Profit lost</th><th>Avg disc.</th><th>Margin</th></tr>{lost_rows}</table></div></div>
<ul><li><b>Meals</b> are discounted most ({C.loc['Meals','Disc']:.1f}% average) and drop to {CB.loc['Meals','21–25%']:.0f}% margin at 21–25% off; at the breach level they lose money ({CB.loc['Meals','>25% (breach)']:.0f}%).</li>
<li>Discounts lift units per line only from {B.loc['No discount','Units/line']:.2f} to {B.loc['21–25%','Units/line']:.2f}, so most discounting gives away margin rather than winning extra sales. New customers get more discount ({d[d.CustomerType=='New'].Discount.mean():.1f}%) than returning ones ({d[d.CustomerType=='Returning'].Discount.mean():.1f}%).</li></ul>"""))

pages.append(page(7, "Q3 · High sellers, low profit", "Q3 · Products that sell a lot but earn little", f"""
<div class="kpis">{kpi("Volume traps: units", f"{vt['u%']:.0f}%", "of all units sold", "bad")}{kpi("Volume traps: profit", f"{vt['p%']:.0f}%", "of total profit", "bad")}
{kpi("Stars: profit", f"{q.loc['Stars','p%']:.0f}%", f"{int(q.loc['Stars','n'])} products")}{kpi("Hidden gems: profit", f"{q.loc['Hidden gems','p%']:.0f}%", f"{int(q.loc['Hidden gems','n'])} products")}</div>
{fh(f_gap, 680, 330)}
<table><tr><th>Volume trap</th><th>Units share</th><th>Profit share</th><th>Margin</th><th>Avg discount</th><th>Profit lost to discounts</th></tr>{trap_rows}</table>
<h3>Why they earn so little</h3><ul>
<li><b>High cost of goods:</b> French Fries, Cola, Veg Burger and Chicken Biryani cost 70–85% of their menu price before any discount.</li>
<li><b>Heavy promotion:</b> these items carry the highest average discounts (6–8%), which wipes out most of the remaining margin.</li>
<li><b>They drive traffic:</b> they appear in the most frequent baskets, so the fix is to reprice, cut costs and bundle them, not to remove them.</li></ul>"""))

pages.append(page(8, "Q4 · Price sensitivity", "Q4 · Which products can take a price rise?", f"""
<div class="two">{fh(f_test, 330, 270)}{fh(f_dr, 330, 270)}</div>
<h3>Evidence</h3><ul class="small">
<li><b>Natural price test:</b> 11 items were repriced in Dec 2025 (+6% to +10%). Against the trend of unchanged items (+{price_base:.0f}% growth), 8 lost 3% of volume or less (green dots near 0, left chart).</li>
<li><b>Price-sensitive:</b> Veg Burger lost {abs(S.loc['Veg Burger','Volume vs trend %']):.0f}% of volume at +{S.loc['Veg Burger','Price change %']:.0f}%; Samosa {abs(S.loc['Samosa (2 pc)','Volume vs trend %']):.0f}%; Hakka Noodles {abs(S.loc['Hakka Noodles','Volume vs trend %']):.0f}%.</li>
<li><b>Discount response:</b> burgers, pizza, fries, cola, onion rings and veg puff sell 15–30% more units per line at 15%+ off; most beverages, desserts and combos barely react.</li></ul>
<h3>Pricing recommendation</h3><table><tr><th>Product</th><th>Margin (12 m)</th><th>Evidence used</th><th>Action</th></tr>{price_rec}</table>
<p class="note">Raising prices by <b>5%</b> on the {len(cands)} low-sensitivity, below-average-margin items adds about <b>{inr(gain5)}</b> profit a year
(<b>{inr(gain8)}</b> at 8%), staying within the 10% sensitivity limit. Estimated from the last 12 months, using each item's measured or estimated elasticity.</p>"""))

pages.append(page(9, "Q5 · Promotions and bundles", "Q5 · Promotions and bundling to lift profit", f"""
<div class="two">{fh(f_pairs, 330, 250, legend=False)}{fh(f_bask, 330, 250, legend=False)}</div>
<h3>Suggested bundles</h3><table><tr><th>Bundle</th><th>List price</th><th>Bundle price (10% off)</th><th>Anchor margin today</th><th>Bundle margin</th></tr>{bundle_rows()}</table>
<h3>Promotion rules</h3><ul>
<li><b>Bundle, don't discount:</b> replace 15–25% item discounts on burgers, fries and biryani with combos that add a high-margin drink or dessert. The customer still gets a deal and margin goes up.</li>
<li><b>Swap the default drink:</b> burger meals default to Iced Tea or Fresh Lime Soda (67–70% margin) instead of Cola (18%).</li>
<li><b>Add-on prompts at checkout</b> for Cold Coffee, Brownie and Garlic Bread: {single:.0f}% of orders have a single item, and multi-item orders are worth {aov2/aov1:.1f}× as much.</li>
<li><b>New-customer offers</b> as a fixed ₹ amount on orders above ₹300, instead of a % off thin-margin items.</li>
<li><b>Festive and weekend combos</b> in Oct–Nov and on weekends instead of deeper discounts.</li></ul>"""))

pages.append(page(10, "Action plan", "Recommendations and action plan", f"""
<div class="two"><div class="box green"><b>Quick wins (0–4 weeks)</b><ol class="small">
<li><b>Hard cap at 25%</b> in the app; <b>cap Meals and volume traps at 15%</b>. At current volumes this recovers about {inr(cap_gain)} profit a year.</li>
<li><b>Promote Stars:</b> feature Cold Coffee, Garlic Bread, Brownie and Lime Soda as add-ons.</li>
<li><b>Launch 6 bundles</b> (page 9), with Iced Tea as the default drink in burger meals.</li>
<li><b>Price +5% to +8%</b> on {len(cands)} low-sensitivity items: about {inr(gain5)}–{inr(gain8)} a year.</li>
<li><b>Fix data:</b> lock category values and make discount entry required.</li></ol></div>
<div class="box"><b>Long-term (1–6 months)</b><ol class="small"><li><b>Cost engineering</b> for Veg Burger, French Fries, Chicken Biryani and Cola: renegotiate suppliers, adjust portion sizes or switch to an own-brand drink.</li>
<li><b>Menu engineering</b> on the product matrix: push Hidden gems, rethink Underperformers.</li><li><b>Personalised promotions</b> by customer type instead of blanket % discounts.</li>
<li><b>City price tests</b> before chain-wide changes, staying under 10% per change.</li><li><b>Monthly review</b> of product profit and discount impact on the dashboard.</li></ol></div></div>
<h3>How success will be measured (next 2 quarters)</h3>
<table><tr><th>KPI</th><th>Now</th><th>Target</th></tr>
<tr><td>Overall profit margin</td><td>{k['margin']:.1f}%</td><td>{k['margin']+2:.0f}%+</td></tr>
<tr><td>Profit lost to discounts (share of profit)</td><td>{100*k['discount_given']/k['profit']:.0f}%</td><td>≤ 9%</td></tr>
<tr><td>Discount lines above 25%</td><td>{len(br):,}</td><td>0</td></tr>
<tr><td>Volume traps' share of profit</td><td>{vt['p%']:.0f}%</td><td>15%+</td></tr>
<tr><td>Single-item orders</td><td>{single:.0f}%</td><td>55%</td></tr>
<tr><td>Average order value</td><td>{inr(k['aov'])}</td><td>{inr(k['aov']*1.1)} (+10%)</td></tr></table>
<div class="box"><b>Interactive dashboard</b>: <a href="{LINK}">case-studies.onrender.com/tastybites</a><br><span class="small">Overview, Product profitability, High sellers low profit,
Discount impact, Price sensitivity (with a what-if price simulator), Bundles &amp; promotions, Dataset and Data &amp; assumptions. Clicking any chart element filters every page.</span></div>"""))

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>TastyBites pricing & profitability report</title><style>{css}</style>
<script>{plotly_js}</script></head><body>{''.join(pages)}</body></html>"""
(OUT / "report.html").write_text(html)

async def to_pdf():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page()
        await pg.goto(f"file://{OUT/'report.html'}"); await pg.wait_for_timeout(4000)
        await pg.pdf(path=str(OUT / "TastyBites_Pricing_Profitability_Report.pdf"), format="A4", print_background=True,
                     margin=dict(top="0", bottom="0", left="0", right="0"))
        await b.close()
asyncio.run(to_pdf()); print("done")
