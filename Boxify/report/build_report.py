"""Build the Boxify churn PDF report (HTML -> PDF with Chromium). Run from the repo root."""
import sys, base64, asyncio
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np, pandas as pd
import plotly, plotly.express as px
from Boxify.data import DF as d, QUALITY, MODEL, COEFS, kpis, monthly_churn
from Boxify.helpers import rate_by, ORDER
from common.ui import inr

OUT = Path(__file__).parent
LINK = "https://case-studies.onrender.com/boxify"
REPO = "https://github.com/KVAlwaysLearning/case-studies/tree/main/Boxify"
TITLE = "Why subscribers cancel and who will cancel next · Boxify customer churn report"
CREDITS = (f'Dashboard: <a href="{LINK}">case-studies.onrender.com/boxify</a><span class="sep">|</span>KV'
           f'<span class="sep">|</span>GitHub: <a href="{REPO}">KVAlwaysLearning / case-studies / Boxify</a>')

INK, MUTED = "#1F2A24", "#5F6B64"
PALETTE = ["#0F7A3D", "#7CC08F", "#C9A227", "#2F6F8F", "#B5523B", "#8E9A93"]
STATUS = {"Active": "#0F7A3D", "Churned": "#B5523B"}
PLAN = {"Monthly": "#B5523B", "Quarterly": "#C9A227", "Annual": "#0F7A3D"}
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


k = kpis(d); mc = monthly_churn(d)
age = rate_by(d, "AgeGroup"); age = age[age.AgeGroup != "Unknown"]
plan = rate_by(d, "SubscriptionType"); loc = rate_by(d, "Location", sort="desc"); loc = loc[loc.Location != "Unknown"]
pay = rate_by(d, "PaymentMode", sort="desc"); eng = rate_by(d, "EngagementBand")
P = plan.set_index("SubscriptionType"); A = age.set_index("AgeGroup"); E = eng.set_index("EngagementBand")
act, ch = d[~d.Churned], d[d.Churned]
corr = np.corrcoef(d.EngagementScore, d.Churned)[0, 1]
hm = d[d.AgeGroup != "Unknown"].pivot_table(index="AgeGroup", columns="SubscriptionType", values="Churned", aggfunc="mean") * 100
hm = hm[["Monthly", "Quarterly", "Annual"]]
hi = act[act.RiskBand == "High risk"]; med = act[act.RiskBand == "Medium risk"]
last12 = mc.tail(12); canc_pm = last12.Cancellations.mean(); act_pm = last12.Active.mean()
saved_6m = canc_pm * 0.10 * 6; saved_mrr = saved_6m * d.MonthlyValue.mean()
lowe = d[d.EngagementScore <= 40]
r = MODEL["rule"]

def ret(plan_name, m):
    g = d[d.SubscriptionType == plan_name]; el = g[g.JoinDate <= pd.Timestamp("2026-11-30") - pd.DateOffset(months=m)]
    return 100 * ((~el.Churned) | (el.TenureMonths > m - 0.05)).mean()

# ---- charts ----
f_trend = px.line(mc[mc.Month >= "2024-03-01"], x="Month", y="ChurnRate", markers=True, title="Monthly churn rate (Mar 2024 – Nov 2026)")
f_trend.update_yaxes(title=None, ticksuffix="%"); f_trend.update_xaxes(title=None)
f_trend.add_vrect(x0="2025-11-15", x1="2026-11-30", fillcolor="#B5523B", opacity=0.07, line_width=0, layer="below",
                  annotation_text="last 12 months", annotation_position="top left", annotation_font_color="#B5523B")
f_joins = px.bar(mc, x="Month", y=["NewSubscribers", "Cancellations"], barmode="group", title="New subscribers vs cancellations per month")
f_joins.update_yaxes(title=None); f_joins.update_xaxes(title=None)
f_joins.for_each_trace(lambda t: t.update(name={"NewSubscribers": "New subscribers", "Cancellations": "Cancellations"}[t.name],
                                          marker_color={"NewSubscribers": "#0F7A3D", "Cancellations": "#B5523B"}[t.name]))
f_age = px.bar(age, x="AgeGroup", y="Churn rate %", text_auto=".0f", title="Churn rate by age group"); f_age.update_traces(marker_color="#0F7A3D")
f_age.update_yaxes(title=None, ticksuffix="%"); f_age.update_xaxes(title=None)
f_plan = px.bar(plan, x="SubscriptionType", y="Churn rate %", color="SubscriptionType", color_discrete_map=PLAN, text_auto=".0f", title="Churn rate by plan")
f_plan.update_yaxes(title=None, ticksuffix="%"); f_plan.update_xaxes(title=None)
f_loc = px.bar(loc.sort_values("Churn rate %"), y="Location", x="Churn rate %", orientation="h", text_auto=".0f", title="Churn rate by location")
f_loc.update_traces(marker_color="#2F6F8F"); f_loc.update_xaxes(title=None, ticksuffix="%"); f_loc.update_yaxes(title=None)
f_eng = px.bar(eng, x="EngagementBand", y="Churn rate %", text_auto=".0f", title="Churn rate by engagement level"); f_eng.update_traces(marker_color="#0F7A3D")
f_eng.update_yaxes(title=None, ticksuffix="%"); f_eng.update_xaxes(title=None, tickfont=dict(size=9))
hb = d.assign(Bin=(d.EngagementScore // 5 * 5).clip(upper=95)).groupby(["Bin", "Status"]).size().reset_index(name="Subscribers")
f_hist = px.bar(hb, x="Bin", y="Subscribers", color="Status", barmode="overlay", opacity=0.75, color_discrete_map=STATUS,
                title="Engagement score: active vs churned")
f_hist.update_xaxes(title="Engagement score"); f_hist.update_yaxes(title=None)
cs = d.groupby(["SubscriptionType", "Status"]).TotalSpent.mean().reset_index()
cs["SubscriptionType"] = pd.Categorical(cs.SubscriptionType, ORDER["SubscriptionType"], ordered=True); cs = cs.sort_values("SubscriptionType")
f_clv = px.bar(cs, x="SubscriptionType", y="TotalSpent", color="Status", barmode="group", text_auto=".3s", color_discrete_map=STATUS,
               title="Average lifetime value by plan: churned vs active")
f_clv.update_yaxes(title=None, tickprefix="₹"); f_clv.update_xaxes(title=None)
rc = []
for pl in ["Monthly", "Quarterly", "Annual"]:
    for m in range(0, 25):
        rc.append({"Plan": pl, "Months": m, "Still subscribed %": ret(pl, m)})
f_ret = px.line(pd.DataFrame(rc), x="Months", y="Still subscribed %", color="Plan", color_discrete_map=PLAN, title="Retention curve: % still subscribed after N months")
f_ret.update_yaxes(title=None, ticksuffix="%", range=[0, 102]); f_ret.update_xaxes(title="Months since joining", dtick=3)
f_ret.add_vline(x=6, line_dash="dot", line_color="#B5523B")
co = COEFS[~COEFS.Feature.str.startswith("SubscriptionType")].copy()
nice = lambda f: {"EngagementScore": "Engagement score (+1 std)", "Age": "Age (+1 std)"}.get(f, f.replace("PaymentMode_", "Payment: ").replace("Location_", "Location: ").replace("Gender_", "Gender: "))
co["Driver"] = co.Feature.map(nice); co = co.reindex(co.Coefficient.abs().sort_values(ascending=False).index).head(10).sort_values("OddsRatio")
co["Effect"] = np.where(co.OddsRatio > 1, "Raises risk", "Lowers risk")
f_co = px.bar(co, x="OddsRatio", y="Driver", orientation="h", color="Effect", text_auto=".2f",
              color_discrete_map={"Raises risk": "#B5523B", "Lowers risk": "#0F7A3D"}, title="Churn drivers (odds ratio; 1 = no effect)")
f_co.add_vline(x=1, line_dash="dot", line_color=MUTED); f_co.update_xaxes(title=None); f_co.update_yaxes(title=None)
hr = d.copy(); hr["Predicted"] = pd.cut(hr.RiskScore, np.linspace(0, 1, 11), labels=[f"{i*10}–{i*10+10}%" for i in range(10)], include_lowest=True)
cal = hr[hr.JoinDate <= pd.Timestamp("2026-05-31")].groupby("Predicted", observed=True).EarlyChurn.mean().reset_index()
cal["Actual %"] = 100 * cal.EarlyChurn; cal["Predicted"] = cal.Predicted.astype(str)
f_cal = px.bar(cal, x="Predicted", y="Actual %", text_auto=".0f", title="Actual early churn by predicted risk"); f_cal.update_traces(marker_color="#2F6F8F")
f_cal.update_yaxes(title=None, ticksuffix="%"); f_cal.update_xaxes(title="Predicted risk", tickfont=dict(size=9))

desc = d[["Age", "TotalSpent", "BoxesReceived", "EngagementScore", "TenureMonths"]].describe().T
stats_rows = "".join(f"<tr><td>{i}</td><td>{r['mean']:,.1f}</td><td>{r['50%']:,.1f}</td><td>{r['std']:,.1f}</td><td>{r['min']:,.1f}</td><td>{r['max']:,.1f}</td></tr>" for i, r in desc.iterrows())
hm_rows = "".join(f"<tr><td>{a}</td>" + "".join(f"<td class='{'bad' if v >= 75 else ''}'>{v:.0f}%</td>" for v in hm.loc[a]) + "</tr>" for a in hm.index)
pay_rows = "".join(f"<tr><td>{r.PaymentMode}</td><td>{r.Customers:,}</td><td>{r._7:.1f}%</td></tr>" for r in pay.itertuples())
eng_rows = "".join(f"<tr><td>{r.EngagementBand}</td><td>{r.Customers:,}</td><td>{r._7:.0f}%</td><td>{r.Tenure:.1f} mo</td></tr>" for r in eng.itertuples())

shot = base64.b64encode((OUT / "dash_overview.png").read_bytes()).decode()
plotly_js = (Path(plotly.__file__).parent / "package_data" / "plotly.min.js").read_text()
css = (OUT / "report.css").read_text()

def page(n, kicker, title, body):
    return f"""<section class="page"><header class="ph"><span class="topic">{kicker}</span><span class="hco">Boxify</span></header>
    <h2>{title}</h2>{body}<div class="credits">{CREDITS}</div>
    <footer class="pf"><span class="ftitle">{TITLE}</span><span class="pnum">{n}<span class="ptot"> / 10</span></span></footer></section>"""

def kpi(label, val, note="", tone=""):
    return f'<div class="kpi {tone}"><div class="kl">{label}</div><div class="kv">{val}</div><div class="kn">{note}</div></div>'

up = k["monthly_churn_12m"] - k["monthly_churn_prev"]
pages = [f"""<section class="page cover">
  <div class="band"><div class="cover-top"><div class="logo">BX</div><div><div class="cbrand">Boxify</div><div class="muted">Online subscription box service · lifestyle products</div></div></div>
    <h1>Why subscribers cancel,<br>and who will cancel next</h1>
    <p class="lead">E-commerce customer churn analysis: exploratory analysis, churn drivers, a predictive model and retention
    recommendations from three years of subscriber data (Dec 2023 – Nov 2026).</p></div>
  <div class="cover-body">
    <div class="kpis">{kpi("Subscribers", f"{k['customers']:,}", f"{k['active']:,} active")}{kpi("Monthly churn", f"{k['monthly_churn_12m']:.1f}%", f"{up:+.1f} pts vs prior year", "bad")}
    {kpi("Cancel within 6 months", f"{k['early_share']:.0f}%", "of all cancellations", "bad")}{kpi("Revenue lost / year", inr(k['lost_arr_12m']), "last 12 months' cancellations", "bad")}</div>
    <img class="shot" src="data:image/png;base64,{shot}">
    <div class="caption">Interactive dashboard (Boxify overview). Seven dashboards with filters and click-to-filter across all pages.</div>
    <div class="prep">
      <div><span class="pl">Prepared by</span><span class="pvv">KV</span></div>
      <div><span class="pl">Interactive dashboard</span><a href="{LINK}">case-studies.onrender.com/boxify</a></div>
      <div><span class="pl">GitHub</span><a href="{REPO}">KVAlwaysLearning / case-studies / Boxify</a></div>
      <div><span class="pl">Report date</span><span class="pvv">December 2026</span></div>
    </div>
  </div></section>"""]

pages.append(page(2, "Summary of findings", "Executive summary", f"""
<div class="box"><b>The problem.</b> Boxify's monthly churn has risen to <b>{k['monthly_churn_12m']:.1f}%</b> over the last 12 months
(<b>{up:+.1f} pts</b> on the year before), and <b>{k['early_share']:.0f}%</b> of cancellations happen before a subscriber completes 6 months.
Management wants churn down <b>5–10% in 6 months</b>, the high-risk segments identified and a retention plan.</div>
<h3>Key findings</h3><ol class="findings">
<li><b>Churn is an early-life problem.</b> Only {ret('Monthly', 6):.0f}% of Monthly subscribers are still subscribed after 6 months, against {ret('Quarterly', 6):.0f}% on Quarterly; Annual plans lock customers in for 12 months.</li>
<li><b>Engagement is the strongest signal.</b> Churn falls from {E.loc[ORDER['EngagementBand'][0], 'Churn rate %']:.0f}% for very low engagement to {E.loc[ORDER['EngagementBand'][-1], 'Churn rate %']:.0f}% for very high (correlation {corr:.2f}). Churned subscribers averaged {ch.EngagementScore.mean():.0f}/100 vs {act.EngagementScore.mean():.0f} for active ones.</li>
<li><b>Young, Monthly subscribers are the riskiest group:</b> 18–24 year-olds on Monthly plans churn at {hm.loc['18–24', 'Monthly']:.0f}%; Monthly churn overall is {P.loc['Monthly', 'Churn rate %']:.0f}% vs {P.loc['Annual', 'Churn rate %']:.0f}% on Annual.</li>
<li><b>Location and payment matter:</b> Jaipur, Indore and Lucknow churn most ({loc.iloc[2]['Churn rate %']:.0f}–{loc.iloc[0]['Churn rate %']:.0f}%); card payers churn least ({pay.set_index('PaymentMode').loc['Card', 'Churn rate %']:.0f}%).</li>
<li><b>Churn is expensive:</b> a churned subscriber is worth {inr(k['clv_churned'])} vs {inr(k['clv_active'])} for an active one, and last year's cancellations removed {inr(k['lost_mrr_12m'])} of monthly revenue ({inr(k['lost_arr_12m'])} a year).</li>
<li><b>Churners can be predicted.</b> A logistic-regression model scores early-churn risk with AUC {MODEL['auc']:.2f}; its top 10% riskiest subscribers churned {100*MODEL['top10_churn_rate']:.0f}% of the time. {len(hi):,} active subscribers are high risk today.</li></ol>
<h3>Top recommendations</h3><div class="two">
<div class="box green"><b>Quick wins (0–4 weeks)</b><ul><li>Call/message the {len(hi):,} high-risk active subscribers with a save offer</li>
<li>Re-engagement journey when engagement score drops below 40</li><li>Nudge Monthly subscribers to Quarterly/Annual with a first-switch discount</li>
<li>Push card autopay at sign-up and renewal</li></ul></div>
<div class="box"><b>Long-term (1–6 months)</b><ul><li>90-day onboarding programme for new subscribers</li><li>Personalised boxes and a loyalty tier for 6+ month subscribers</li>
<li>Fix the experience in Jaipur, Indore and Lucknow</li><li>Monthly churn-risk scoring and campaign tracking on the dashboard</li></ul></div></div>
<p class="note">Target: a 5–10% reduction takes monthly churn from {k['monthly_churn_12m']:.1f}% to <b>{k['monthly_churn_12m']*0.9:.1f}–{k['monthly_churn_12m']*0.95:.1f}%</b>. A 10% cut saves about <b>{saved_6m:,.0f}</b> subscribers over 6 months, worth roughly <b>{inr(saved_mrr)}</b> a month in recurring revenue.</p>"""))

pages.append(page(3, "Business context", "Business context, KPIs and data", f"""
<div class="two"><div><h3>Objectives</h3><ul><li>Reduce churn by <b>5–10%</b> over the next 6 months</li><li>Identify high-risk customer segments</li>
<li>Recommend strategies to retain subscribers and increase loyalty</li></ul>
<h3>Business questions</h3><ol><li>Which segments (age, location, plan) churn most?</li><li>How does engagement relate to churn?</li>
<li>What is the lifetime value of churned vs active customers?</li><li>Can we predict potential churners?</li><li>Which retention strategies should we run?</li></ol></div>
<div><h3>KPI definitions</h3><table><tr><th>KPI</th><th>Definition</th></tr>
<tr><td>Churn rate</td><td>Cancellations in a month ÷ active at month start</td></tr><tr><td>Lifetime value (CLV)</td><td>Total paid by the customer (TotalSpent)</td></tr>
<tr><td>Engagement rate</td><td>Avg EngagementScore; % scoring above 60</td></tr><tr><td>Subscription duration</td><td>Months from join to cancel (or 30 Nov 2026)</td></tr>
<tr><td>Retention by segment</td><td>Churn rate by age, location, plan, payment</td></tr><tr><td>Revenue lost</td><td>Monthly value of last 12 months' cancellations × 12</td></tr></table></div></div>
<h3>Data and cleaning</h3><table><tr><th>Item</th><th>Detail</th></tr>
<tr><td>Dataset</td><td>boxify_customers.csv: {QUALITY['raw_rows']:,} subscribers who joined 1 Dec 2023 – 30 Nov 2026; 12 cities; 3 plans</td></tr>
<tr><td>Columns</td><td>CustomerID, JoinDate, CancelDate, Age, Gender, Location, SubscriptionType, TotalSpent, BoxesReceived, EngagementScore, PaymentMode</td></tr>
<tr><td>Missing values</td><td>Age: {QUALITY['missing_age']} blanks → age group "Unknown". Location: {QUALITY['missing_location']} blanks → "Unknown". CancelDate blank = active (by design)</td></tr>
<tr><td>Duplicates</td><td>{QUALITY['duplicates']} duplicate customer IDs</td></tr>
<tr><td>Derived fields</td><td>Status, tenure (months), tenure band, age group, engagement band, monthly value, early churn (&lt; 6 months), model risk score</td></tr></table>
<h3>Assumptions</h3><ul class="small"><li>Synthetic dataset built for this case study; no external behavioural data is used.</li>
<li>Renewals are monthly in value terms: ₹999/box Monthly, ₹2,697/quarter (₹899/box), ₹9,588/year (₹799/box). Churn can only happen at the end of a cycle, so Annual customers can't leave before month 12.</li>
<li>EngagementScore (0–100) stands in for logins and box interactions, as the dataset has no login counts.</li>
<li>Tools: Python (pandas, scikit-learn, Plotly) in Google Colab; dashboards built with Plotly Dash and deployed on Render.</li></ul>"""))

pages.append(page(4, "Exploratory data analysis", "Exploratory analysis: summary and trends", f"""
<table><tr><th>Field (per subscriber)</th><th>Mean</th><th>Median</th><th>Std dev</th><th>Min</th><th>Max</th></tr>{stats_rows}</table>
<div class="kpis">{kpi("Overall churn", f"{k['churn_pct']:.1f}%", "of all subscribers ever")}{kpi("Avg duration", f"{k['duration']:.1f} mo", f"churned {k['duration_churned']:.1f} mo")}
{kpi("Avg engagement", f"{k['engagement']:.0f}/100", f"{k['engaged_pct']:.0f}% score above 60")}{kpi("Avg CLV", inr(k['clv_all']), "per subscriber")}</div>
{fh(f_trend, 680, 250, legend=False)}
{fh(f_joins, 680, 230)}
<p class="note"><b>Trend.</b> Churn settled at 7–8% a month through 2025, then <b>jumped to {mc.set_index('Month').loc['2025-12-01', 'ChurnRate']:.1f}% in December 2025</b> and has stayed around 9% since,
while sign-ups kept growing. Early 2024 values are noisy because the subscriber base was still small.</p>"""))

pages.append(page(5, "Q1 · Churn by segment", "Q1 · Which customer segments churn the most?", f"""
<div class="two">{fh(f_age, 330, 250, legend=False)}{fh(f_plan, 330, 250, legend=False)}</div>
<div class="two">{fh(f_loc, 330, 330, legend=False)}
<div><h3>Churn rate by age and plan</h3><table><tr><th>Age</th><th>Monthly</th><th>Quarterly</th><th>Annual</th></tr>{hm_rows}</table>
<h3>By payment mode</h3><table><tr><th>Payment</th><th>Subscribers</th><th>Churn</th></tr>{pay_rows}</table></div></div>
<h3>Insights</h3><ul>
<li><b>Age:</b> churn falls steadily with age, from {A.loc['18–24', 'Churn rate %']:.0f}% (18–24) to {A.loc['45–54', 'Churn rate %']:.0f}% (45–54). Younger subscribers also engage less ({A.loc['18–24', 'Engagement']:.0f} vs {A.loc['45–54', 'Engagement']:.0f}).</li>
<li><b>Plan:</b> Monthly ({P.loc['Monthly', 'Churn rate %']:.0f}%) is the biggest risk and holds {100*P.loc['Monthly', 'Customers']/len(d):.0f}% of subscribers; the highest-risk cell is <b>18–24 on Monthly ({hm.loc['18–24', 'Monthly']:.0f}%)</b>.</li>
<li><b>Location:</b> Jaipur, Indore and Lucknow churn 8–11 points more than Chennai and Pune. <b>Gender</b> makes little difference.</li></ul>"""))

pages.append(page(6, "Q2 · Engagement and churn", "Q2 · How does engagement relate to churn?", f"""
<div class="kpis">{kpi("Engagement: active", f"{act.EngagementScore.mean():.0f}/100", "", "")}{kpi("Engagement: churned", f"{ch.EngagementScore.mean():.0f}/100", "", "bad")}
{kpi("Correlation", f"{corr:.2f}", "engagement vs churned")}{kpi("Low engagement (≤ 40)", f"{100*len(lowe)/len(d):.0f}%", f"of subscribers · {100*lowe.Churned.mean():.0f}% churn", "bad")}</div>
<div class="two">{fh(f_eng, 330, 280, legend=False)}{fh(f_hist, 330, 280)}</div>
<div class="two"><div><table><tr><th>Engagement level</th><th>Subscribers</th><th>Churn</th><th>Avg stay</th></tr>{eng_rows}</table></div>
<div><h3>Insights</h3><ul><li>Engagement has a <b>strong negative relationship</b> with churn (r = {corr:.2f}): each step down in engagement adds 15–30 points of churn.</li>
<li>Highly engaged subscribers stay <b>{E.loc[ORDER['EngagementBand'][-1], 'Tenure']:.0f} months</b> on average, against {E.loc[ORDER['EngagementBand'][0], 'Tenure']:.0f} for the least engaged.</li>
<li>The two groups barely overlap: most churners score 20–55 and most active subscribers 55–90, so the score works as an <b>early warning</b>.</li></ul></div></div>"""))

pages.append(page(7, "Q3 · Lifetime value", "Q3 · Lifetime value of churned vs active customers", f"""
<div class="kpis">{kpi("Avg CLV: churned", inr(k['clv_churned']), f"stayed {k['duration_churned']:.1f} months", "bad")}{kpi("Avg CLV: active", inr(k['clv_active']), "paid so far")}
{kpi("Monthly revenue lost", inr(k['lost_mrr_12m']), "last 12 months' cancellations", "bad")}{kpi("Early-churn shortfall", inr(k['early_shortfall']), "lost by leaving before month 6", "bad")}</div>
<div class="two">{fh(f_clv, 330, 290)}{fh(f_ret, 330, 290)}</div>
<h3>Insights</h3><ul>
<li>An active subscriber has already paid <b>{k['clv_active']/k['clv_churned']:.1f}×</b> as much as a churned one ({inr(k['clv_active'])} vs {inr(k['clv_churned'])}). Every extra month retained adds about ₹800–1,000.</li>
<li>Annual subscribers are the most valuable (churned or not), because they pay a year upfront.</li>
<li>Retention after 6 months: <b>Monthly {ret('Monthly', 6):.0f}%</b>, Quarterly {ret('Quarterly', 6):.0f}%, Annual {ret('Annual', 6):.0f}% (locked in). At 12 months: Monthly {ret('Monthly', 12):.0f}%, Quarterly {ret('Quarterly', 12):.0f}%, Annual {ret('Annual', 12):.0f}%.</li>
<li><b>Revenue lost due to churn:</b> {inr(k['lost_mrr_12m'])} a month ({inr(k['lost_arr_12m'])} a year) from last year's cancellations. Customers who left before month 6 cost a further {inr(k['early_shortfall'])} against a 6-month stay.</li></ul>"""))

pages.append(page(8, "Q4 · Churn prediction", "Q4 · Can we predict potential churners?", f"""
<div class="kpis">{kpi("Model quality (AUC)", f"{MODEL['auc']:.2f}", "0.5 = guess, 1 = perfect")}{kpi("Accuracy", f"{100*MODEL['accuracy']:.0f}%", f"precision {100*MODEL['precision']:.0f}% · recall {100*MODEL['recall']:.0f}%")}
{kpi("Top 10% riskiest", f"{100*MODEL['top10_churn_rate']:.0f}%", f"churned (avg {100*MODEL['base_rate']:.0f}%)")}{kpi("High-risk active", f"{len(hi):,}", f"{inr(hi.MonthlyValue.sum())}/month at risk", "bad")}</div>
<div class="two">{fh(f_co, 330, 300)}{fh(f_cal, 330, 300, legend=False)}</div>
<div class="two"><div><h3>Approach</h3><ul class="small">
<li><b>Target:</b> cancelling within the first 6 months (the business definition of churn in the brief).</li>
<li><b>Model:</b> logistic regression on plan, location, gender, payment mode, age and engagement score. Trained on {MODEL['train_rows']:,} subscribers who joined 6+ months ago and tested on {MODEL['test_rows']:,}.</li>
<li>Annual plans can't churn before month 12, so plan is a structural driver and is left off the chart.</li>
<li>Predicted risk lines up with reality: the 90–100% band really churned {cal['Actual %'].iloc[-1]:.0f}% of the time.</li></ul></div>
<div class="box green"><b>A simple rule the team can use today:</b><br>{r['text']} covers {100*r['share']:.0f}% of subscribers, and <b>{100*r['early_churn_rate']:.0f}%</b> of them cancel within 6 months (vs {100*r['others_rate']:.0f}% of everyone else).
<br><br><b>Today's active base:</b> {len(hi):,} high risk · {len(med):,} medium risk · {len(act)-len(hi)-len(med):,} low risk.</div></div>"""))

pages.append(page(9, "Q5 · Retention strategies", "Q5 · Retention campaigns for high-risk customers", f"""
<table class="seg"><tr><th>Who</th><th>Why they are at risk</th><th>Personalised offer / engagement tactic</th><th>Channel &amp; timing</th></tr>
<tr><td><b>High-risk active subscribers</b><br><span class="muted">{len(hi):,} people · model risk ≥ 60%</span></td><td>Low engagement, Monthly plan, riskier city or payment mode</td><td>"Stay" offer: next box 30% off or a free add-on; ask for box preferences to personalise</td><td>Phone/WhatsApp within 7 days; follow up before next renewal</td></tr>
<tr><td><b>New subscribers (first 90 days)</b><br><span class="muted">{(act.TenureMonths<6).sum():,} active are under 6 months</span></td><td>{k['early_share']:.0f}% of all cancellations happen before month 6</td><td>Onboarding journey: welcome call, style quiz, unboxing tips, a surprise in box 3</td><td>Email + app at days 1, 7, 30, 60, 90</td></tr>
<tr><td><b>Low engagement (score ≤ 40)</b><br><span class="muted">{100*len(lowe)/len(d):.0f}% of subscribers · {100*lowe.Churned.mean():.0f}% churn</span></td><td>Not using the app or interacting with boxes</td><td>Re-engagement trigger: "rate your box", product swaps, skip-a-month instead of cancel</td><td>Automated when the score drops below 40</td></tr>
<tr><td><b>18–24 on Monthly plans</b><br><span class="muted">{hm.loc['18–24', 'Monthly']:.0f}% churn</span></td><td>Price-sensitive, low commitment</td><td>Student/youth Quarterly bundle; referral credits; social sharing rewards</td><td>Instagram + in-app, at month 2 renewal</td></tr>
<tr><td><b>Monthly-plan subscribers</b><br><span class="muted">{P.loc['Monthly', 'Churn rate %']:.0f}% churn</span></td><td>Can cancel every month</td><td>Upgrade offer: switch to Quarterly/Annual and get a bonus box or 10% off</td><td>At renewal, months 2–4</td></tr>
<tr><td><b>Jaipur, Indore, Lucknow</b><br><span class="muted">{loc.iloc[2]['Churn rate %']:.0f}–{loc.iloc[0]['Churn rate %']:.0f}% churn</span></td><td>Higher churn than metros: check delivery times, product fit and pricing locally</td><td>Regional product picks, delivery guarantee, local influencer partnerships</td><td>Pilot for one quarter</td></tr>
<tr><td><b>Non-card payers</b><br><span class="muted">Other {pay.set_index('PaymentMode').loc['Other', 'Churn rate %']:.0f}% · PayPal {pay.set_index('PaymentMode').loc['PayPal', 'Churn rate %']:.0f}%</span></td><td>No autopay, so failed or forgotten renewals</td><td>Card/UPI autopay incentive (₹100 credit), payment-failure reminders</td><td>At sign-up and 3 days before renewal</td></tr></table>
<h3>Loyalty programme</h3><ul><li><b>Tiers by tenure:</b> Silver (3 months), Gold (6 months), Platinum (12 months), with free upgrades, early access and birthday boxes.</li>
<li><b>Points for engagement:</b> rate boxes, write reviews and refer friends. This raises the engagement score, which the analysis shows drives retention.</li>
<li><b>Exit survey + pause option:</b> offer "pause for a month" before cancellation is confirmed, and record the reason for every cancellation.</li></ul>"""))

pages.append(page(10, "Action plan", "Recommendations and action plan", f"""
<div class="two"><div class="box green"><b>Quick wins (0–4 weeks)</b><ol class="small">
<li><b>Save campaign</b> for the {len(hi):,} high-risk active subscribers ({inr(hi.MonthlyValue.sum())}/month at risk).</li>
<li><b>Engagement alert:</b> automatic re-engagement when a score drops below 40.</li><li><b>Pause instead of cancel</b> option in the cancellation flow.</li>
<li><b>Plan upgrade offer</b> to Monthly subscribers at renewal (Quarterly churn is {P.loc['Monthly', 'Churn rate %']-P.loc['Quarterly', 'Churn rate %']:.0f} points lower).</li>
<li><b>Autopay push</b> with a ₹100 credit for card/UPI autopay.</li></ol></div>
<div class="box"><b>Long-term (1–6 months)</b><ol class="small"><li><b>90-day onboarding programme</b> to fix early-life churn.</li>
<li><b>Personalisation:</b> preference quiz and box customisation to lift engagement.</li><li><b>Loyalty tiers</b> rewarding tenure and engagement.</li>
<li><b>Regional review</b> of Jaipur, Indore and Lucknow (delivery, assortment, price).</li><li><b>Monthly model refresh</b>, with campaign A/B tests tracked on the dashboard.</li></ol></div></div>
<h3>How success will be measured (next 6 months)</h3>
<table><tr><th>KPI</th><th>Now</th><th>Target</th></tr>
<tr><td>Monthly churn rate</td><td>{k['monthly_churn_12m']:.1f}%</td><td>{k['monthly_churn_12m']*0.9:.1f}–{k['monthly_churn_12m']*0.95:.1f}% (−5 to −10%)</td></tr>
<tr><td>Share of cancellations before 6 months</td><td>{k['early_share']:.0f}%</td><td>≤ 60%</td></tr>
<tr><td>Monthly-plan retention at 6 months</td><td>{ret('Monthly', 6):.0f}%</td><td>45%</td></tr>
<tr><td>Subscribers with engagement above 60</td><td>{k['engaged_pct']:.0f}%</td><td>40%</td></tr>
<tr><td>High-risk active subscribers</td><td>{len(hi):,}</td><td>−25%</td></tr>
<tr><td>Revenue lost to churn (annualised)</td><td>{inr(k['lost_arr_12m'])}</td><td>−10%</td></tr></table>
<p class="note">A 10% cut in monthly churn keeps about <b>{saved_6m:,.0f}</b> extra subscribers over 6 months, worth roughly <b>{inr(saved_mrr)}</b> of monthly recurring revenue (≈{inr(saved_mrr*12)} a year).</p>
<div class="box"><b>Interactive dashboard</b>: <a href="{LINK}">case-studies.onrender.com/boxify</a><br><span class="small">Overview, Churn by segment, Engagement &amp; churn,
Lifetime value &amp; revenue, Churn prediction, Dataset and Data &amp; assumptions, with plan, location and join-date filters. Clicking any chart element filters every page.</span></div>"""))

html = f"""<!DOCTYPE html><html><head><meta charset="utf-8"><title>Boxify customer churn report</title><style>{css}</style>
<script>{plotly_js}</script></head><body>{''.join(pages)}</body></html>"""
(OUT / "report.html").write_text(html)

async def to_pdf():
    from playwright.async_api import async_playwright
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto(f"file://{OUT/'report.html'}"); await pg.wait_for_timeout(4000)
        await pg.pdf(path=str(OUT / "Boxify_Churn_Analysis_Report.pdf"), format="A4", print_background=True,
                     margin=dict(top="0", bottom="0", left="0", right="0"))
        await b.close()
asyncio.run(to_pdf()); print("done")
