"""Build the GlowUp marketing campaign ROI PDF report. Run from the repo root."""
import sys, base64, asyncio
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np, pandas as pd
import plotly, plotly.express as px, plotly.graph_objects as go
from GlowUp.data import DF as d, QUALITY, kpis, summary, conv_index, budget_plan, ROI_BANDS, PLAN_MULT
from common.ui import inr

OUT = Path(__file__).parent
LINK = "https://case-studies.onrender.com/glowup"
REPO = "https://github.com/KVAlwaysLearning/case-studies/tree/main/GlowUp"
TITLE = "Which campaigns pay back, and where should the budget go? · GlowUp marketing campaign ROI report"
CREDITS = (f'Dashboard: <a href="{LINK}">case-studies.onrender.com/glowup</a><span class="sep">|</span>KV'
           f'<span class="sep">|</span>GitHub: <a href="{REPO}">KVAlwaysLearning / case-studies / GlowUp</a>')
INK, MUTED = "#1F2A24", "#5F6B64"
PALETTE = ["#0F7A3D", "#7CC08F", "#C9A227", "#2F6F8F", "#B5523B", "#8E9A93"]
CH = {"Social Media": "#2F6F8F", "Influencer": "#A14C8C", "Email": "#0F7A3D", "Event": "#C9A227"}
RED, GREEN = "#B5523B", "#0F7A3D"
QORDER = ["Q1 Dec–Feb", "Q2 Mar–May", "Q3 Jun–Aug", "Q4 Sep–Nov"]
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


def pct(v, n=0):
    return f"{v:.{n}f}%"


# ---------------- numbers ----------------
k = kpis(d)
ch = summary(d, "Channel").set_index("Channel")
fm = summary(d, ["Channel", "Format"]); F = fm.set_index("Format")
top4 = ["Newsletter", "Retargeting ads", "Win-back email", "Micro influencer"]
t4s, t4r = F.loc[top4, "Spend"].sum() / d.Spend.sum() * 100, F.loc[top4, "Revenue"].sum() / d.RevenueGenerated.sum() * 100
mac = F.loc["Macro influencer"]
traps = d[d.LeadTrap]
tr_lead = 100 * traps.LeadsGenerated.sum() / d.LeadsGenerated.sum(); tr_conv = 100 * traps.Conversions.sum() / d.Conversions.sum()
tr_roi = 100 * (traps.RevenueGenerated.sum() - traps.Spend.sum()) / traps.Spend.sum()
loss = d[d["ROI %"] < 0]
qs = summary(d, "Quarter").set_index("Quarter"); qi = conv_index(d, "Quarter").set_index("Quarter")["Conversion index"]
mi = conv_index(d, "Month").set_index("Month")["Conversion index"]
plan = budget_plan(); P = plan.set_index("Format")
cur_s, cur_r, new_s, new_r = plan.Current.sum(), plan["Current revenue"].sum(), plan.Plan.sum(), plan["Expected revenue"].sum()
cur_roi, new_roi = 100 * (cur_r - cur_s) / cur_s, 100 * (new_r - new_s) / new_s
same = budget_plan(cur_s); same_r = same["Expected revenue"].sum(); same_roi = 100 * (same_r - cur_s) / cur_s
pq = conv_index(d, ["Product", "Quarter"]).set_index(["Product", "Quarter"])["Conversion index"]


def short(r):
    t, p, f = r.CampaignName.split(" | ")
    return f"{r.CampaignID[3:]} {f} · {t}"


# ---------------- charts ----------------
m = d.groupby("Month")[["Spend", "RevenueGenerated"]].sum().reset_index().rename(columns={"RevenueGenerated": "Revenue"})
f_month = px.line(m, x="Month", y=["Spend", "Revenue"], markers=True, title="Monthly spend and revenue (by start month)",
                  color_discrete_map={"Spend": RED, "Revenue": GREEN})
f_month.update_yaxes(title=None, tickprefix="₹"); f_month.update_xaxes(title=None, dtick="M2", tickformat="%b %y")
cs = ch.reset_index().melt(id_vars="Channel", value_vars=["Spend share %", "Revenue share %"], var_name="Measure")
f_share = px.bar(cs, x="Channel", y="value", color="Measure", barmode="group", text_auto=".0f",
                 color_discrete_map={"Spend share %": RED, "Revenue share %": GREEN}, title="Share of spend vs share of revenue")
f_share.update_yaxes(title=None, ticksuffix="%"); f_share.update_xaxes(title=None)
a = d.copy(); a["Label"] = a.apply(short, axis=1)
top = a.sort_values("ROI %").tail(10)
f_top = px.bar(top, x="ROI %", y="Label", orientation="h", color="Channel", color_discrete_map=CH, text_auto=".0f", title="Top 10 campaigns by ROI")
f_top.update_layout(barmode="relative"); f_top.update_xaxes(title=None, ticksuffix="%"); f_top.update_yaxes(title=None, tickfont=dict(size=8), categoryorder="total ascending")
bot = a.sort_values("ROI %").head(10)
f_bot = px.bar(bot, x="ROI %", y="Label", orientation="h", color="Channel", color_discrete_map=CH, text_auto=".0f", title="Bottom 10 campaigns by ROI")
f_bot.update_layout(barmode="relative"); f_bot.update_xaxes(title=None, ticksuffix="%"); f_bot.update_yaxes(title=None, tickfont=dict(size=8), categoryorder="total descending")
fr = fm.sort_values("ROI %")
f_fmt = px.bar(fr, x="ROI %", y="Format", orientation="h", color="Channel", color_discrete_map=CH, text_auto=".0f", title="ROI by campaign format")
f_fmt.update_layout(barmode="relative"); f_fmt.update_xaxes(title=None, ticksuffix="%"); f_fmt.update_yaxes(title=None, categoryorder="total ascending")
f_sc = px.scatter(d, x="Spend", y="RevenueGenerated", color="Channel", size="Conversions", size_max=22, log_x=True, log_y=True,
                  color_discrete_map=CH, title="Spend vs revenue per campaign (log)")
lo, hi = d.Spend.min() * .8, d.Spend.max() * 1.2
f_sc.add_scatter(x=[lo, hi], y=[lo, hi], mode="lines", line=dict(dash="dot", color=RED), name="Break-even")
f_sc.update_xaxes(title="Spend (₹)"); f_sc.update_yaxes(title="Revenue (₹)")
c2 = ch.reset_index()
f_conv = px.bar(c2.sort_values("Conversions", ascending=False), x="Channel", y="Conversions", color="Channel", color_discrete_map=CH,
                text_auto=",", title="Conversions by channel")
f_conv.update_yaxes(title=None); f_conv.update_xaxes(title=None)
f_cpa = px.bar(c2.sort_values("CPA"), x="Channel", y="CPA", color="Channel", color_discrete_map=CH, text_auto=".0f",
               title="Cost per acquisition (₹, lower is better)")
f_cpa.update_yaxes(title=None, tickprefix="₹"); f_cpa.update_xaxes(title=None)
f_fc = px.scatter(fm, x="CPA", y="Conv rate %", size="Spend", color="Channel", text="Format", color_discrete_map=CH, size_max=38,
                  title="Format: cost per acquisition vs lead-to-customer rate (bubble = spend)")
f_fc.update_traces(textposition="top center", textfont_size=9)
f_fc.update_xaxes(title="Cost per acquisition (₹)", range=[0, 2600]); f_fc.update_yaxes(title="Conversion rate", ticksuffix="%", range=[-3, 37])
s = d.copy()
f_lq = px.scatter(s, x="LeadsGenerated", y="Conv rate %", color="LeadQuality", size="Spend", size_max=22, log_x=True,
                  color_discrete_map={"Normal": GREEN, "High leads, low conversion": RED}, title="Leads vs conversion rate per campaign (bubble = spend)")
f_lq.add_hline(y=5, line_dash="dot", line_color=RED); f_lq.add_vline(x=d.LeadsGenerated.median(), line_dash="dot", line_color=MUTED)
f_lq.update_xaxes(title="Leads (log)"); f_lq.update_yaxes(title="Conversion rate", ticksuffix="%")
lf = fm.sort_values("Leads").melt(id_vars="Format", value_vars=["Leads", "Conversions"], var_name="Measure")
f_lf = px.bar(lf, x="value", y="Format", color="Measure", barmode="group", orientation="h", log_x=True,
              color_discrete_map={"Leads": "#2F6F8F", "Conversions": GREEN}, title="Leads vs conversions by format (log)")
f_lf.update_xaxes(title=None); f_lf.update_yaxes(title=None, tickfont=dict(size=9))
qq = summary(d, ["Quarter", "Channel"])
f_q = px.bar(qq, x="Quarter", y="ROI %", color="Channel", barmode="group", color_discrete_map=CH, category_orders={"Quarter": QORDER},
             title="ROI by quarter and channel")
f_q.update_yaxes(title=None, ticksuffix="%"); f_q.update_xaxes(title=None)
mm = mi.reset_index()
f_mi = px.line(mm, x="Month", y="Conversion index", markers=True, title="Conversion index by month (100 = format average)")
f_mi.update_traces(line_color=GREEN); f_mi.add_hline(y=100, line_dash="dot", line_color=MUTED)
f_mi.update_yaxes(title=None); f_mi.update_xaxes(title=None, dtick="M2", tickformat="%b %y")
pl = plan.melt(id_vars="Format", value_vars=["Current", "Plan"], var_name="Budget")
f_plan = px.bar(pl, x="value", y="Format", color="Budget", barmode="group", orientation="h",
                color_discrete_map={"Current": "#8E9A93", "Plan": GREEN}, title="Quarterly spend by format: current vs plan")
f_plan.update_xaxes(title=None, tickprefix="₹"); f_plan.update_yaxes(title=None, autorange="reversed", tickfont=dict(size=9))

# ---------------- tables ----------------
ch_rows = ""
for i, r in ch.iterrows():
    ctr = "n/a (offline)" if np.isnan(r["CTR %"]) else f"{r['CTR %']:.2f}%"
    ch_rows += (f"<tr><td>{i}</td><td>{int(r.Campaigns)}</td><td>{inr(r.Spend)}</td><td>{r['Spend share %']:.0f}%</td><td>{inr(r.Revenue)}</td>"
                f"<td><b>{r['ROI %']:.0f}%</b></td><td>{int(r.Conversions):,}</td><td>{inr(r.CPA)}</td><td>{r['Conv rate %']:.1f}%</td><td>{ctr}</td></tr>")
desc = d[["Spend", "LeadsGenerated", "Conversions", "RevenueGenerated", "ROI %", "CPA", "CTR %", "Days"]].describe().T
stats_rows = "".join(f"<tr><td>{i}</td><td>{r['mean']:,.1f}</td><td>{r['50%']:,.1f}</td><td>{r['std']:,.1f}</td><td>{r['min']:,.1f}</td><td>{r['max']:,.1f}</td></tr>" for i, r in desc.iterrows())
fmt_rows = "".join(f"<tr><td>{r.Format}</td><td>{r.Channel}</td><td>{int(r.Campaigns)}</td><td>{inr(r.Spend)}</td><td>{r['Spend share %']:.0f}%</td>"
                   f"<td class='{'bad' if r['ROI %'] < 50 else ''}'><b>{r['ROI %']:.0f}%</b></td><td>{inr(r.CPA)}</td><td>{r['Conv rate %']:.1f}%</td></tr>"
                   for _, r in fm.sort_values("ROI %", ascending=False).iterrows())
WHY = {"Giveaway contest": "Entrants want the prize, not the product", "Macro influencer": "Broad audience, not skincare buyers",
       "College fest sampling": "Free samples to students on small budgets", "Mall pop-up": "Walk-in sign-ups for freebies, no follow-up"}
tg = traps.groupby("Format").agg(n=("CampaignID", "size"), S=("Spend", "sum"), L=("LeadsGenerated", "sum"), C=("Conversions", "sum"),
                                 R=("RevenueGenerated", "sum")).sort_values("L", ascending=False)
trap_rows = "".join(f"<tr><td>{f}</td><td>{int(r.n)}</td><td>{inr(r.S)}</td><td>{int(r.L):,}</td><td>{int(r.C):,}</td><td class='bad'>{100*r.C/r.L:.1f}%</td>"
                    f"<td>{100*(r.R-r.S)/r.S:.0f}%</td><td>{WHY.get(f, '')}</td></tr>" for f, r in tg.iterrows())
plan_rows = "".join(f"<tr><td>{r.Format}</td><td>{r.ROAS:.2f}×</td><td>{inr(r.Current)}</td><td><b>{inr(r.Plan)}</b></td>"
                    f"<td class='{'bad' if r.Action == 'Cut back' else 'good' if r.Action == 'Scale up' else ''}'>{r['Change %']:+.0f}% · {r.Action}</td>"
                    f"<td>{inr(r['Expected revenue'])}</td></tr>" for _, r in plan.iterrows())
plan_rows += (f"<tr class='tot'><td><b>Total</b></td><td>{cur_r/cur_s:.2f}× → {new_r/new_s:.2f}×</td><td>{inr(cur_s)}</td><td><b>{inr(new_s)}</b></td>"
              f"<td>{100*(new_s/cur_s-1):+.0f}%</td><td><b>{inr(new_r)}</b></td></tr>")

shot = base64.b64encode((OUT / "dash_overview.png").read_bytes()).decode()
plotly_js = (Path(plotly.__file__).parent / "package_data" / "plotly.min.js").read_text()
css = (OUT / "report.css").read_text()


def page(n, kicker, title, body):
    return f"""<section class="page"><header class="ph"><span class="topic">{kicker}</span><span class="hco">GlowUp</span></header>
    <h2>{title}</h2>{body}<div class="credits">{CREDITS}</div>
    <footer class="pf"><span class="ftitle">{TITLE}</span><span class="pnum">{n}<span class="ptot"> / 10</span></span></footer></section>"""


def kpi(label, val, note="", tone=""):
    return f'<div class="kpi {tone}"><div class="kl">{label}</div><div class="kv">{val}</div><div class="kn">{note}</div></div>'


n_news = int((top.CampaignName.str.endswith('Newsletter')).sum())
best_c, worst_c = d.loc[d["ROI %"].idxmax()], d.loc[d["ROI %"].idxmin()]
pages = [f"""<section class="page cover">
  <div class="band"><div class="cover-top"><div class="logo">GU</div><div><div class="cbrand">GlowUp</div><div class="muted">Beauty &amp; skincare startup · online and offline marketing</div></div></div>
    <h1>Which campaigns pay back,<br>and where should the budget go?</h1>
    <p class="lead">Marketing campaign ROI analysis: ROI by campaign, channel effectiveness and cost per acquisition, campaigns with
    many leads but few customers, timing, and a next-quarter budget plan, from 127 campaigns run Dec 2025 – Nov 2026.</p></div>
  <div class="cover-body">
    <div class="kpis">{kpi("Campaign spend", inr(k['spend']), f"{k['campaigns']} campaigns")}{kpi("Overall ROI", pct(k['roi']), f"revenue {inr(k['revenue'])}")}
    {kpi("Cost per acquisition", inr(k['cpa']), f"{k['conversions']:,} customers")}{kpi("Macro influencers", f"{mac['Spend share %']:.0f}% of spend", f"at {mac['ROI %']:.0f}% ROI", "bad")}</div>
    <img class="shot" src="data:image/png;base64,{shot}">
    <div class="caption">Interactive dashboard (GlowUp overview). Eight dashboards with filters, click-to-filter and a budget planner.</div>
    <div class="prep">
      <div><span class="pl">Prepared by</span><span class="pvv">KV</span></div>
      <div><span class="pl">Interactive dashboard</span><a href="{LINK}">case-studies.onrender.com/glowup</a></div>
      <div><span class="pl">GitHub</span><a href="{REPO}">KVAlwaysLearning / case-studies / GlowUp</a></div>
      <div><span class="pl">Report date</span><span class="pvv">December 2026</span></div>
    </div>
  </div></section>"""]

pages.append(page(2, "Summary of findings", "Executive summary", f"""
<div class="box"><b>The problem.</b> GlowUp spent <b>{inr(k['spend'])}</b> on 127 campaigns in 12 months and earned <b>{inr(k['revenue'])}</b>
in attributed revenue (<b>{k['roi']:.0f}% ROI</b>, ₹{k['roas']:.2f} back for every ₹1). Management wants to know which campaigns and channels
deliver, and how to split next quarter's budget.</div>
<h3>Key findings</h3><ol class="findings">
<li><b>Email is the best channel:</b> {ch.loc['Email','ROI %']:.0f}% ROI and {inr(ch.loc['Email','CPA'])} per customer, on only {ch.loc['Email','Spend share %']:.0f}% of spend.</li>
<li><b>The budget is in the wrong place:</b> macro influencers took <b>{mac['Spend share %']:.0f}%</b> of spend for {mac['ROI %']:.0f}% ROI. The four best formats
(newsletters, retargeting ads, win-back emails, micro influencers) used {t4s:.0f}% of spend and brought {t4r:.0f}% of revenue.</li>
<li><b>Events barely break even:</b> {ch.loc['Event','ROI %']:.0f}% ROI and the highest cost per customer ({inr(ch.loc['Event','CPA'])}). Small skin-care workshops are the exception ({F.loc['Skin-care workshop','ROI %']:.0f}% ROI).</li>
<li><b>{len(loss)} campaigns lost money</b>, using {inr(loss.Spend.sum())} ({100*loss.Spend.sum()/d.Spend.sum():.0f}% of spend): mostly mall pop-ups, college sampling, giveaways and macro-influencer posts.</li>
<li><b>Lead traps:</b> {len(traps)} campaigns brought {tr_lead:.0f}% of all leads but only {tr_conv:.0f}% of customers. Their audiences wanted freebies, not products.</li>
<li><b>Timing:</b> Jun–Aug (monsoon) took {qs.loc['Q3 Jun–Aug','Spend']/d.Spend.sum()*100:.0f}% of spend at only {qs.loc['Q3 Jun–Aug','ROI %']:.0f}% ROI, while Oct–Nov (festive and wedding season) converts best.</li></ol>
<h3>Top recommendations</h3><div class="two">
<div class="box green"><b>Quick wins (next quarter)</b><ul><li>Scale newsletters, win-back emails and retargeting ads (+50% to +100%)</li>
<li>Double micro-influencer spend; halve macro-influencer spend</li><li>Stop college sampling and giveaways; cut mall pop-ups by half</li>
<li>Planned quarter: {inr(new_s)} (vs {inr(cur_s)}) for an expected {inr(new_r)} revenue, ROI {cur_roi:.0f}% → {new_roi:.0f}%</li></ul></div>
<div class="box"><b>Long-term</b><ul><li>Grow the email list (it caps the best channel)</li><li>Time big pushes for Oct–Nov; keep monsoon spend lean</li>
<li>Match products to seasons: SPF in summer, lip tints in festive months</li><li>Track ROI per campaign with UTM links and promo codes</li></ul></div></div>"""))

pages.append(page(3, "Business context", "Business context, KPIs and data", f"""
<div class="two"><div><h3>Objectives</h3><ul><li>Identify the most effective campaigns by conversions and revenue</li><li>Calculate ROI for each campaign</li>
<li>Recommend budget allocation for future campaigns</li></ul>
<h3>Business questions</h3><ol><li>Which campaigns delivered the highest ROI?</li><li>Which channels are most effective for conversions and cost per acquisition?</li>
<li>Which campaigns generated many leads but few conversions, and why?</li><li>How should next quarter's budget be allocated?</li><li>Which strategies would improve ROI?</li></ol></div>
<div><h3>KPI definitions</h3><table><tr><th>KPI</th><th>Definition</th></tr>
<tr><td>ROI %</td><td>(Revenue − Spend) ÷ Spend × 100</td></tr><tr><td>ROAS</td><td>Revenue ÷ Spend</td></tr>
<tr><td>Cost per acquisition</td><td>Spend ÷ Conversions</td></tr><tr><td>Cost per lead</td><td>Spend ÷ Leads</td></tr>
<tr><td>Conversion rate</td><td>Conversions ÷ Leads</td></tr><tr><td>CTR</td><td>Clicks ÷ Impressions (digital only)</td></tr>
<tr><td>Conversion index</td><td>Conversions ÷ what the campaign's format normally achieves (100 = average)</td></tr></table></div></div>
<h3>Data and cleaning</h3><table><tr><th>Item</th><th>Detail</th></tr>
<tr><td>Dataset</td><td>glowup_campaigns.csv: {QUALITY['raw_rows']} campaigns, 1 Dec 2025 – 30 Nov 2026, 4 channels, 10 formats, 5 products, ₹</td></tr>
<tr><td>Columns</td><td>CampaignID, CampaignName, StartDate, EndDate, Channel, Spend, LeadsGenerated, Conversions, RevenueGenerated, Clicks, Impressions</td></tr>
<tr><td>Offline events</td><td>{QUALITY['events']} events have no clicks or impressions by design: left blank and excluded from CTR only</td></tr>
<tr><td>Missing digital data</td><td>{QUALITY['missing_clicks_digital']} missing clicks, {QUALITY['missing_impr_digital']} missing impressions ({QUALITY['missing_both_digital']} both). Filled from the format's median CTR and impressions per ₹; flagged as imputed</td></tr>
<tr><td>Derived fields</td><td>Theme, product and format (from CampaignName), month, quarter, duration, ROI, ROAS, CPA, CPL, conversion rate, CTR, ROI band, lead quality</td></tr></table>
<h3>Assumptions</h3><ul class="small"><li>Synthetic dataset built for this case study; only the last 12 months are available. Duplicates: {QUALITY['duplicates']}.</li>
<li>Revenue is taken as attributed in the data; overlap between campaigns is not adjusted. Spend includes media, fees, events and creative; product cost is not included.</li>
<li>Imputed clicks and impressions only affect engagement metrics; ROI, CPA and conversions never use them. Likes and shares are not in the data.</li>
<li>A campaign belongs to the month it starts in. Tools: Python (pandas, Plotly) in Google Colab; dashboards with Plotly Dash on Render.</li></ul>"""))

pages.append(page(4, "Exploratory data analysis", "Exploratory analysis: summary and trends", f"""
<table><tr><th>Field (per campaign)</th><th>Mean</th><th>Median</th><th>Std dev</th><th>Min</th><th>Max</th></tr>{stats_rows}</table>
<table><tr><th>Channel</th><th>Campaigns</th><th>Spend</th><th>Share</th><th>Revenue</th><th>ROI</th><th>Conversions</th><th>CPA</th><th>Conv. rate</th><th>CTR</th></tr>{ch_rows}</table>
<div class="two">{fh(f_month, 330, 250)}{fh(f_share, 330, 250)}</div>
<div class="three"><div class="box"><b>Skewed spend.</b> The median campaign spends {inr(d.Spend.median())}, but 8 macro-influencer campaigns average {inr(mac['Spend']/mac['Campaigns'])} each.</div>
<div class="box"><b>Mean ROI {d['ROI %'].mean():.0f}% vs overall {k['roi']:.0f}%.</b> Many small, cheap campaigns do very well; a few expensive ones pull the total down.</div>
<div class="box"><b>Monthly swings.</b> July spend nearly equals revenue (big macro-influencer pushes in monsoon); Oct–Nov return the most per ₹.</div></div>"""))

pages.append(page(5, "Q1 · Campaign ROI", "Q1 · Which campaigns delivered the highest ROI?", f"""
<div class="two">{fh(f_top, 330, 330)}{fh(f_bot, 330, 330)}</div>
<div class="two">{fh(f_fmt, 330, 300)}{fh(f_sc, 330, 300)}</div>
<h3>Insights</h3><ul>
<li><b>Best campaigns are cheap and targeted:</b> {n_news} of the top 10 are newsletters, the rest retargeting ads and a win-back email (best: {best_c.CampaignID}, {best_c.CampaignName.split(' | ')[0]} lip-tint newsletter, {best_c['ROI %']:.0f}% ROI on {inr(best_c.Spend)}). Festive and Valentine themes dominate.</li>
<li><b>Worst campaigns are expensive and broad:</b> college sampling, mall pop-ups, a macro-influencer post and a giveaway (worst: {worst_c.CampaignID}, {worst_c['ROI %']:.0f}%).</li>
<li>Every format except mall pop-ups and college sampling is profitable on average, but returns range from {F['ROI %'].min():.0f}% to {F['ROI %'].max():.0f}%: <b>format matters more than channel</b>.</li></ul>"""))

pages.append(page(6, "Q2 · Channel effectiveness", "Q2 · Which channels convert best, and at what cost?", f"""
<div class="two">{fh(f_conv, 330, 210, legend=False)}{fh(f_cpa, 330, 210, legend=False)}</div>
{fh(f_fc, 680, 255)}
<table><tr><th>Format</th><th>Channel</th><th>Campaigns</th><th>Spend</th><th>Share</th><th>ROI</th><th>CPA</th><th>Conv. rate</th></tr>{fmt_rows}</table>
<ul class="small"><li><b>Influencer</b> brings the most customers ({int(ch.loc['Influencer','Conversions']):,}) but at {inr(ch.loc['Influencer','CPA'])} each; micro influencers ({inr(F.loc['Micro influencer','CPA'])}) are 3× cheaper than macro ({inr(F.loc['Macro influencer','CPA'])}).</li>
<li><b>Email</b> converts 27% of its leads: subscribers already trust the brand. <b>Retargeting</b> works for the same reason.</li></ul>"""))

pages.append(page(7, "Q3 · High leads, low conversion", "Q3 · Campaigns with many leads but few customers", f"""
<div class="kpis">{kpi("Lead-trap campaigns", f"{len(traps)}", f"{inr(traps.Spend.sum())} spend", "bad")}{kpi("Share of leads", f"{tr_lead:.0f}%")}
{kpi("Share of customers", f"{tr_conv:.0f}%", "", "bad")}{kpi("Their combined ROI", f"{tr_roi:.0f}%", "", "bad")}</div>
<div class="two">{fh(f_lq, 330, 300)}{fh(f_lf, 330, 300)}</div>
<table><tr><th>Format</th><th>Campaigns</th><th>Spend</th><th>Leads</th><th>Customers</th><th>Conv. rate</th><th>ROI</th><th>Why</th></tr>{trap_rows}</table>
<h3>Why it happens</h3><ul>
<li><b>Low-intent audiences:</b> giveaway entrants, college students given free samples and mall walk-ins sign up because it's free, not because they want to buy.</li>
<li><b>Audience mismatch:</b> macro influencers reach millions of followers, few of whom buy skincare at GlowUp's price point.</li>
<li><b>No follow-up:</b> leads from events and contests get no nurture sequence, so they go cold. Feeding them into email and retargeting would recover some value.</li></ul>
<p class="note">Rule: more leads than the median campaign ({int(d.LeadsGenerated.median()):,}) and a lead-to-customer rate under 5%.</p>"""))

pages.append(page(8, "Timing and products", "Timing: when campaigns work best", f"""
<div class="two">{fh(f_q, 330, 290)}{fh(f_mi, 330, 290, legend=False)}</div>
<table><tr><th>Quarter</th><th>Campaigns</th><th>Spend</th><th>Share of spend</th><th>ROI</th><th>Conv. index</th></tr>
{''.join(f"<tr><td>{q}</td><td>{int(qs.loc[q,'Campaigns'])}</td><td>{inr(qs.loc[q,'Spend'])}</td><td>{qs.loc[q,'Spend share %']:.0f}%</td><td class='{'bad' if qs.loc[q,'ROI %']<50 else ''}'><b>{qs.loc[q,'ROI %']:.0f}%</b></td><td>{qi[q]:.0f}</td></tr>" for q in QORDER)}</table>
<table><tr><th>Product · conversion index</th>{''.join(f'<th>{q}</th>' for q in QORDER)}</tr>
{''.join(f"<tr><td>{p}</td>" + ''.join(f"<td class='{'good' if pq[(p,q)]>=110 else 'bad' if pq[(p,q)]<=85 else ''}'>{pq[(p,q)]:.0f}</td>" for q in QORDER) + "</tr>" for p in ['Sunscreen SPF 50','Matte Lip Tint','Vitamin C Serum','Hydrating Moisturiser','Full Range'])}</table>
<ul class="small"><li><b>Oct–Nov</b> (festive and wedding season) and <b>Feb, Apr</b> convert 18–28% above normal. <b>July–September</b> are the weakest months, yet Jun–Aug received the most money.</li>
<li><b>Products have seasons:</b> sunscreen does best Mar–Aug and worst in winter; lip tints peak Dec–Feb (Valentine, year-end) and in the festive season.</li>
<li>The conversion index compares each campaign with its own format's average, so a cheap email month isn't mistaken for a good season.</li></ul>"""))

pages.append(page(9, "Q4 · Budget allocation", "Q4 · How to allocate next quarter's budget", f"""
<div class="kpis">{kpi("Current quarter (average)", inr(cur_s), f"ROI {cur_roi:.0f}%")}{kpi("Planned quarter", inr(new_s), f"{100*(new_s/cur_s-1):+.0f}% spend")}
{kpi("Expected revenue", inr(new_r), f"{100*(new_r/cur_r-1):+.0f}% vs {inr(cur_r)}", "good")}{kpi("Expected ROI", f"{new_roi:.0f}%", f"from {cur_roi:.0f}%", "good")}</div>
{fh(f_plan, 680, 300)}
<table><tr><th>Format</th><th>ROAS (12 m)</th><th>Current / qtr</th><th>Plan / qtr</th><th>Change</th><th>Expected revenue</th></tr>{plan_rows}</table>
<p class="note"><b>Method.</b> Current = 12-month spend ÷ 4. Spend up to today's level earns the format's past ROAS; extra spend earns 70% of it
(the best audiences are used first); cuts remove spend at the past ROAS. Keeping the current {inr(cur_s)} budget and putting the savings into the
scale-up formats gives an estimated {inr(same_r)} revenue ({same_roi:.0f}% ROI), but scaling email and retargeting is limited by list and audience size,
so the plan starts leaner and adds budget once results hold. The dashboard's budget planner lets you test other totals.</p>"""))

pages.append(page(10, "Q5 · Strategy and action plan", "Q5 · Strategies to improve ROI", f"""
<div class="two"><div class="box green"><b>Quick wins (0–3 months)</b><ol class="small">
<li><b>Reallocate:</b> apply the plan on page 9 (expected ROI {cur_roi:.0f}% → {new_roi:.0f}%).</li>
<li><b>Email more often to engaged subscribers:</b> weekly newsletter plus win-back flows for lapsed buyers; test subject lines and send times.</li>
<li><b>Always-on retargeting</b> for site visitors and cart abandoners, fed by prospecting ads.</li>
<li><b>Swap 1 macro for 8–10 micro influencers</b> with skincare-focused audiences; pay partly on promo-code sales.</li>
<li><b>Stop</b> college sampling and pure giveaways; require a purchase or a first-order code to enter.</li></ol></div>
<div class="box"><b>Long-term (3–12 months)</b><ol class="small"><li><b>Grow the email list</b> from every channel (pop-up sign-ups, influencer codes, site pop-ups): it caps the best channel.</li>
<li><b>Seasonal calendar:</b> biggest pushes in Oct–Nov and Feb; SPF campaigns Mar–Jun; lip tints in festive months; lean monsoon spend.</li>
<li><b>Nurture every lead:</b> automatic email/WhatsApp follow-up for event and contest leads within 48 hours.</li>
<li><b>Better tracking:</b> UTM links and unique promo codes per campaign; add likes, shares and repeat purchases to measure engagement and lifetime value.</li>
<li><b>Test and learn:</b> keep 10% of budget for new formats; scale only what beats 150% ROI.</li></ol></div></div>
<h3>How success will be measured (next 2 quarters)</h3>
<table><tr><th>KPI</th><th>Now</th><th>Target</th></tr>
<tr><td>Overall marketing ROI</td><td>{k['roi']:.0f}%</td><td>130%+</td></tr>
<tr><td>Cost per acquisition</td><td>{inr(k['cpa'])}</td><td>≤ ₹600</td></tr>
<tr><td>Share of spend on formats above 150% ROI</td><td>{fm.loc[fm['ROI %']>150,'Spend'].sum()/d.Spend.sum()*100:.0f}%</td><td>45%+</td></tr>
<tr><td>Loss-making campaigns per quarter</td><td>{len(loss)/4:.0f}</td><td>≤ 2</td></tr>
<tr><td>Lead-to-customer rate</td><td>{k['conv_rate']:.1f}%</td><td>10%+</td></tr>
<tr><td>Campaigns with complete click/impression tracking</td><td>{100*(1-QUALITY['imputed']/(QUALITY['raw_rows']-QUALITY['events'])):.0f}%</td><td>100%</td></tr></table>
<div class="box"><b>Interactive dashboard</b>: <a href="{LINK}">case-studies.onrender.com/glowup</a><br><span class="small">Overview, Campaign ROI, Channel effectiveness,
High leads low conversion, Timing &amp; products, Budget planner, Dataset and Data &amp; assumptions. Clicking any chart element filters every page.</span></div>"""))

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>GlowUp marketing campaign ROI report</title><style>{css}</style>
<script>{plotly_js}</script></head><body>{''.join(pages)}</body></html>"""
(OUT / "report.html").write_text(html)


async def to_pdf():
    from playwright.async_api import async_playwright
    async with async_playwright() as pw:
        b = await pw.chromium.launch(); pg = await b.new_page()
        await pg.goto(f"file://{OUT/'report.html'}"); await pg.wait_for_timeout(4000)
        await pg.pdf(path=str(OUT / "GlowUp_Marketing_ROI_Report.pdf"), format="A4", print_background=True,
                     margin=dict(top="0", bottom="0", left="0", right="0"))
        await b.close()
asyncio.run(to_pdf()); (OUT / "report.html").unlink(); print("done")
