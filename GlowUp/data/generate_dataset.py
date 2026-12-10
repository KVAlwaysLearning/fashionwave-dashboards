"""Generate the synthetic GlowUp marketing campaign dataset (Dec 2025 – Nov 2026).

Each campaign's funnel is simulated: impressions -> clicks -> leads -> conversions -> revenue,
with rates that depend on the campaign format, product and month (festive and summer peaks).
CampaignName is "<theme> | <product> | <format>". Offline events have no clicks/impressions,
and a few digital campaigns have them missing (tracking gaps) to practise cleaning.
"""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)
OUT = Path(__file__).parent / "glowup_campaigns.csv"

# format: channel, count, spend range, days, funnel (CPM or reach, CTR, lead rate, conv rate, revenue/conversion)
FORMATS = {
    "Prospecting ads":   dict(ch="Social Media", n=22, spend=(40e3, 250e3), days=(10, 30), cpm=150, ctr=.012, lead=.10, conv=.12, rpc=1600),
    "Retargeting ads":   dict(ch="Social Media", n=14, spend=(20e3, 100e3), days=(7, 21),  cpm=220, ctr=.025, lead=.15, conv=.18, rpc=1500),
    "Giveaway contest":  dict(ch="Social Media", n=10, spend=(30e3, 100e3), days=(5, 14),  cpm=130, ctr=.030, lead=.25, conv=.018, rpc=1100),
    "Micro influencer":  dict(ch="Influencer",   n=24, spend=(25e3, 120e3), days=(7, 21),  cpm=150, ctr=.015, lead=.15, conv=.15, rpc=1600),
    "Macro influencer":  dict(ch="Influencer",   n=8,  spend=(300e3, 1.2e6), days=(7, 21), cpm=95,  ctr=.008, lead=.20, conv=.04, rpc=1700),
    "Newsletter":        dict(ch="Email",        n=18, spend=(15e3, 40e3),  days=(1, 3),   cpm=None, ctr=.030, lead=.20, conv=.25, rpc=1450),
    "Win-back email":    dict(ch="Email",        n=12, spend=(10e3, 30e3),  days=(1, 3),   cpm=None, ctr=.022, lead=.18, conv=.30, rpc=1350),
    "Mall pop-up":       dict(ch="Event",        n=8,  spend=(150e3, 600e3), days=(2, 4),  cpm=None, ctr=None, lead=None, conv=.07, rpc=1800),
    "College fest sampling": dict(ch="Event",    n=5,  spend=(80e3, 250e3), days=(1, 3),   cpm=None, ctr=None, lead=None, conv=.03, rpc=900),
    "Skin-care workshop":    dict(ch="Event",    n=6,  spend=(50e3, 120e3), days=(1, 1),   cpm=None, ctr=None, lead=None, conv=.35, rpc=2200),
}
THEMES = {12: "Year-End Sale", 1: "New Year Skin Reset", 2: "Valentine Glow", 3: "Holi Skin Shield", 4: "Summer SPF",
          5: "Summer SPF", 6: "Monsoon Care", 7: "Monsoon Care", 8: "Rakhi Gifting", 9: "Back to College",
          10: "Festive Glow", 11: "Diwali & Wedding"}
SEASON = {12: 1.10, 1: .90, 2: 1.0, 3: .95, 4: 1.05, 5: 1.05, 6: .85, 7: .85, 8: 1.0, 9: .95, 10: 1.30, 11: 1.40}
PRODUCTS = ["Vitamin C Serum", "Sunscreen SPF 50", "Hydrating Moisturiser", "Matte Lip Tint", "Full Range"]


def product_boost(prod, m):
    if prod == "Sunscreen SPF 50":
        return 1.30 if m in (3, 4, 5, 6) else .75
    if prod == "Matte Lip Tint":
        return 1.25 if m in (2, 10, 11, 12) else .9
    return 1.0


rows = []
for fmt, f in FORMATS.items():
    for _ in range(f["n"]):
        start = pd.Timestamp("2025-12-01") + pd.Timedelta(days=int(rng.integers(0, 355)))
        m = start.month
        prod = rng.choice(PRODUCTS, p=[.24, .2, .2, .18, .18])
        days = int(rng.integers(f["days"][0], f["days"][1] + 1))
        end = min(start + pd.Timedelta(days=days - 1), pd.Timestamp("2026-11-30"))
        spend = float(np.exp(rng.uniform(np.log(f["spend"][0]), np.log(f["spend"][1]))))
        mult = SEASON[m] * product_boost(prod, m) * rng.lognormal(0, .18)
        if f["ch"] == "Event":
            imps = clicks = np.nan
            leads = int(spend / {"Mall pop-up": 120, "College fest sampling": 45, "Skin-care workshop": 260}[fmt] * rng.lognormal(0, .15))
        else:
            imps = spend / f["cpm"] * 1000 if f["cpm"] else spend * rng.uniform(3.5, 4.5)   # email: messages delivered
            imps *= rng.lognormal(0, .12)
            # bigger email sends reach colder parts of the list: CTR falls with volume
            ctr = f["ctr"] * rng.lognormal(0, .15) * (1 if f["ch"] != "Email" else (1.2 - spend / 100e3))
            clicks = imps * ctr
            leads = int(clicks * f["lead"] * rng.lognormal(0, .12))
            imps, clicks = int(imps), int(clicks)
        conv = int(round(leads * min(f["conv"] * mult, .9)))
        rev = conv * f["rpc"] * rng.lognormal(0, .10)
        rows.append(dict(StartDate=start, EndDate=end, Channel=f["ch"], Format=fmt, Product=prod, Spend=round(spend, 2),
                         LeadsGenerated=leads, Conversions=conv, RevenueGenerated=round(rev, 2), Clicks=clicks, Impressions=imps))

d = pd.DataFrame(rows).sort_values("StartDate").reset_index(drop=True)
d.insert(0, "CampaignID", [f"GU-C{i+1:03d}" for i in range(len(d))])
d.insert(1, "CampaignName", d.apply(lambda r: f"{THEMES[r.StartDate.month]} | {r.Product} | {r.Format}", axis=1))
# tracking gaps on a few digital campaigns
digital = d.index[d.Channel != "Event"]
gap_c = rng.choice(digital, 9, replace=False)
gap_i = np.r_[gap_c[:3], rng.choice(np.setdiff1d(digital, gap_c), 4, replace=False)]
d.loc[gap_c, "Clicks"] = np.nan
d.loc[gap_i, "Impressions"] = np.nan
d = d[["CampaignID", "CampaignName", "StartDate", "EndDate", "Channel", "Spend", "LeadsGenerated", "Conversions",
       "RevenueGenerated", "Clicks", "Impressions"]]
d["Clicks"] = d["Clicks"].astype("Int64"); d["Impressions"] = d["Impressions"].astype("Int64")
d.to_csv(OUT, index=False, date_format="%Y-%m-%d")
print(len(d), "campaigns written to", OUT)
