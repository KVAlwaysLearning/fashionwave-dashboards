"""Load, clean and enrich GlowUp campaign data; ROI, funnel and budget-planning helpers."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
DATA_PATH = HERE / "data" / "glowup_campaigns.csv"
CHANNELS = ["Social Media", "Influencer", "Email", "Event"]
ROI_BANDS = ["Loss (<0%)", "0–100%", "100–300%", "300%+"]
FORMAT_ORDER = ["Prospecting ads", "Retargeting ads", "Giveaway contest", "Micro influencer", "Macro influencer",
                "Newsletter", "Win-back email", "Mall pop-up", "College fest sampling", "Skin-care workshop"]
# next-quarter plan: change vs the average quarter, by format (see Budget planner)
PLAN_MULT = {"Newsletter": 1.5, "Win-back email": 1.5, "Retargeting ads": 2.0, "Micro influencer": 2.0,
             "Skin-care workshop": 1.5, "Prospecting ads": 1.3, "Macro influencer": 0.5, "Giveaway contest": 0.3,
             "Mall pop-up": 0.5, "College fest sampling": 0.3}


def roi(rev, spend):
    return 100 * (rev - spend) / spend if spend else 0.0


def load():
    raw = pd.read_csv(DATA_PATH, parse_dates=["StartDate", "EndDate"])
    d = raw.copy()
    digital = d["Channel"] != "Event"
    q = {"raw_rows": len(raw), "duplicates": int(raw.duplicated().sum()),
         "events": int((~digital).sum()),
         "missing_clicks_digital": int(d.loc[digital, "Clicks"].isna().sum()),
         "missing_impr_digital": int(d.loc[digital, "Impressions"].isna().sum()),
         "missing_both_digital": int((d.loc[digital, "Clicks"].isna() & d.loc[digital, "Impressions"].isna()).sum()),
         "zero_conversions": int((d["Conversions"] == 0).sum())}
    parts = d["CampaignName"].str.split(" | ", regex=False)
    d["Theme"], d["Product"], d["Format"] = parts.str[0], parts.str[1], parts.str[2]
    d["Month"] = d["StartDate"].dt.to_period("M").dt.to_timestamp()
    d["MonthKey"] = d["Month"].dt.strftime("%Y-%m-%d")
    d["Quarter"] = "Q" + ((d["StartDate"].dt.month % 12) // 3 + 1).astype(str)   # Q1 = Dec–Feb ... Q4 = Sep–Nov
    d["Quarter"] = d["Quarter"].map({"Q1": "Q1 Dec–Feb", "Q2": "Q2 Mar–May", "Q3": "Q3 Jun–Aug", "Q4": "Q4 Sep–Nov"})
    d["Days"] = (d["EndDate"] - d["StartDate"]).dt.days + 1
    d["Mode"] = np.where(digital, "Digital", "Offline")
    # --- impute missing clicks / impressions for digital campaigns from the format's median CTR and CPM
    d["Imputed"] = digital & (d["Clicks"].isna() | d["Impressions"].isna())
    ok = digital & d["Clicks"].notna() & d["Impressions"].notna()
    ctr = (d.loc[ok, "Clicks"] / d.loc[ok, "Impressions"]).groupby(d.loc[ok, "Format"]).median()
    ipr = (d.loc[ok, "Impressions"] / d.loc[ok, "Spend"]).groupby(d.loc[ok, "Format"]).median()
    both = digital & d["Clicks"].isna() & d["Impressions"].isna()
    d.loc[both, "Impressions"] = (d.loc[both, "Spend"] * d.loc[both, "Format"].map(ipr)).round()
    m = digital & d["Impressions"].isna()
    d.loc[m, "Impressions"] = (d.loc[m, "Clicks"] / d.loc[m, "Format"].map(ctr)).round()
    m = digital & d["Clicks"].isna()
    d.loc[m, "Clicks"] = (d.loc[m, "Impressions"] * d.loc[m, "Format"].map(ctr)).round()
    # --- KPIs per campaign
    d["Profit"] = d["RevenueGenerated"] - d["Spend"]
    d["ROI %"] = 100 * d["Profit"] / d["Spend"]
    d["ROAS"] = d["RevenueGenerated"] / d["Spend"]
    d["CPA"] = np.where(d["Conversions"] > 0, d["Spend"] / d["Conversions"].replace(0, np.nan), np.nan)
    d["CPL"] = d["Spend"] / d["LeadsGenerated"]
    d["Conv rate %"] = 100 * d["Conversions"] / d["LeadsGenerated"]
    d["CTR %"] = 100 * d["Clicks"] / d["Impressions"]
    d["ROIBand"] = pd.cut(d["ROI %"], [-1e9, 0, 100, 300, 1e9], labels=ROI_BANDS, right=False).astype(str)
    # lead traps: more leads than the median campaign but conversion rate under 5%
    d["LeadTrap"] = (d["LeadsGenerated"] > d["LeadsGenerated"].median()) & (d["Conv rate %"] < 5)
    d["LeadQuality"] = np.where(d["LeadTrap"], "High leads, low conversion", "Normal")
    # expected conversions if the campaign converted at its format's average rate (to compare timing/products fairly)
    fr = d.groupby("Format")["Conversions"].sum() / d.groupby("Format")["LeadsGenerated"].sum()
    d["ExpConversions"] = d["LeadsGenerated"] * d["Format"].map(fr)
    q["clean_rows"] = len(d)
    q["imputed"] = int(d["Imputed"].sum())
    q["ctr_by_format"] = ctr.to_dict()
    return d, q


DF, QUALITY = load()
FORMATS = [f for f in FORMAT_ORDER if f in set(DF["Format"])]
PRODUCTS = sorted(DF["Product"].unique())
MIN_DATE, MAX_DATE = DF["StartDate"].min().date(), DF["EndDate"].max().date()

DIMS = {"Month": "MonthKey", "Channel": "Channel", "Format": "Format", "Campaign": "CampaignName", "Product": "Product",
        "ROIBand": "ROIBand", "Quarter": "Quarter", "Theme": "Theme", "LeadQuality": "LeadQuality"}
DIM_LABELS = {"Month": "Month", "Channel": "Channel", "Format": "Format", "Campaign": "Campaign", "Product": "Product",
              "ROIBand": "ROI band", "Quarter": "Quarter", "Theme": "Theme", "LeadQuality": "Lead quality"}


def filtered(start=None, end=None, channels=None, products=None):
    d = DF
    if start:
        d = d[d["StartDate"] >= pd.Timestamp(start)]
    if end:
        d = d[d["StartDate"] <= pd.Timestamp(end)]
    if channels:
        d = d[d["Channel"].isin(channels)]
    if products:
        d = d[d["Product"].isin(products)]
    return d


def apply_xf(d, xf, exclude=()):
    for dim, vals in (xf or {}).items():
        if dim in exclude or not vals or dim not in DIMS:
            continue
        d = d[d[DIMS[dim]].astype(str).isin([str(v) for v in vals])]
    return d


def kpis(d):
    s, r, c, l = d["Spend"].sum(), d["RevenueGenerated"].sum(), d["Conversions"].sum(), d["LeadsGenerated"].sum()
    dig = d[d["Mode"] == "Digital"]
    return {"spend": s, "revenue": r, "profit": r - s, "roi": roi(r, s), "roas": r / s if s else 0,
            "conversions": int(c), "leads": int(l), "cpa": s / c if c else 0, "cpl": s / l if l else 0,
            "conv_rate": 100 * c / l if l else 0, "campaigns": len(d),
            "impressions": dig["Impressions"].sum(), "clicks": dig["Clicks"].sum(),
            "ctr": 100 * dig["Clicks"].sum() / dig["Impressions"].sum() if dig["Impressions"].sum() else 0,
            "loss_campaigns": int((d["ROI %"] < 0).sum()), "loss_spend": d.loc[d["ROI %"] < 0, "Spend"].sum()}


def summary(d, by):
    g = d.groupby(by).agg(Campaigns=("CampaignID", "size"), Spend=("Spend", "sum"), Revenue=("RevenueGenerated", "sum"),
                          Leads=("LeadsGenerated", "sum"), Conversions=("Conversions", "sum"),
                          Clicks=("Clicks", "sum"), Impressions=("Impressions", "sum")).reset_index()
    g["ROI %"] = 100 * (g["Revenue"] - g["Spend"]) / g["Spend"]
    g["CPA"] = g["Spend"] / g["Conversions"].replace(0, np.nan)
    g["CPL"] = g["Spend"] / g["Leads"].replace(0, np.nan)
    g["Conv rate %"] = 100 * g["Conversions"] / g["Leads"].replace(0, np.nan)
    g["CTR %"] = 100 * g["Clicks"] / g["Impressions"].replace(0, np.nan)
    g["Spend share %"] = 100 * g["Spend"] / g["Spend"].sum()
    g["Revenue share %"] = 100 * g["Revenue"] / g["Revenue"].sum()
    return g


def conv_index(d, by):
    """Conversions vs what each campaign's format normally achieves: 100 = format average, 120 = 20% better."""
    g = d.groupby(by).agg(Conversions=("Conversions", "sum"), Expected=("ExpConversions", "sum"),
                          Campaigns=("CampaignID", "size"), Spend=("Spend", "sum")).reset_index()
    g["Conversion index"] = 100 * g["Conversions"] / g["Expected"]
    return g


def budget_plan(total=None, scale_eff=0.7, d=None):
    """Next-quarter allocation by format.

    Current = average quarter (12-month spend / 4). Recommended = current x PLAN_MULT (scale proven formats,
    cut weak ones). If `total` is given and differs, the difference is spread over the scale-up formats in
    proportion to their recommended spend (cuts stay fixed). Expected revenue: spend up to the current level
    earns the format's historical ROAS; extra spend earns ROAS x scale_eff (diminishing returns); cuts remove
    spend at the historical ROAS.
    """
    d = DF if d is None else d
    f = summary(d, ["Channel", "Format"])
    f["Format"] = pd.Categorical(f["Format"], FORMAT_ORDER, ordered=True)
    f = f.sort_values("Format").reset_index(drop=True)
    f["Format"] = f["Format"].astype(str)
    f["ROAS"] = f["Revenue"] / f["Spend"]
    f["Current"] = f["Spend"] / 4
    mult = f["Format"].map(PLAN_MULT).fillna(1.0)
    f["Plan"] = f["Current"] * mult
    if total is not None:
        up = mult > 1
        gap = total - f["Plan"].sum()
        f.loc[up, "Plan"] = (f.loc[up, "Plan"] + gap * f.loc[up, "Plan"] / f.loc[up, "Plan"].sum()).clip(lower=0)
    extra = (f["Plan"] - f["Current"]).clip(lower=0)
    f["Expected revenue"] = np.minimum(f["Plan"], f["Current"]) * f["ROAS"] + extra * f["ROAS"] * scale_eff
    f["Current revenue"] = f["Current"] * f["ROAS"]
    f["Change %"] = 100 * (f["Plan"] / f["Current"] - 1)
    f["Action"] = np.select([f["Change %"] > 10, f["Change %"] < -10], ["Scale up", "Cut back"], "Keep")
    return f
