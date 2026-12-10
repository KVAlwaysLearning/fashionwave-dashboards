"""Load, clean and enrich the Boxify subscription data; churn KPIs and cross-filter helpers."""
from pathlib import Path
import json
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
DATA_PATH = HERE / "data" / "boxify_customers.csv"
END = pd.Timestamp("2026-11-30")
CYCLE_MONTHS = {"Monthly": 1, "Quarterly": 3, "Annual": 12}
MONTHLY_VALUE = {"Monthly": 999, "Quarterly": 899, "Annual": 799}  # ₹ per box/month
ENG_LABELS = ["Very low (0–20)", "Low (21–40)", "Medium (41–60)", "High (61–80)", "Very high (81–100)"]
TENURE_LABELS = ["< 3 months", "3–6 months", "6–12 months", "12–24 months", "24+ months"]
AGE_LABELS = ["18–24", "25–34", "35–44", "45–54", "55+"]


def load():
    raw = pd.read_csv(DATA_PATH, parse_dates=["JoinDate", "CancelDate"])
    quality = {"raw_rows": len(raw), "duplicates": int(raw.duplicated("CustomerID").sum()),
               "missing_age": int(raw["Age"].isna().sum()), "missing_location": int(raw["Location"].isna().sum())}
    d = raw.drop_duplicates("CustomerID").copy()
    d["Location"] = d["Location"].fillna("Unknown")
    d["AgeGroup"] = pd.cut(d["Age"], [17, 24, 34, 44, 54, 120], labels=AGE_LABELS).astype(str).replace("nan", "Unknown")
    d["Churned"] = d["CancelDate"].notna()
    d["Status"] = np.where(d["Churned"], "Churned", "Active")
    end = d["CancelDate"].fillna(END)
    d["TenureMonths"] = ((end - d["JoinDate"]).dt.days / 30.44).round(1)
    d["TenureBand"] = pd.cut(d["TenureMonths"], [-1, 3, 6, 12, 24, 1000], labels=TENURE_LABELS).astype(str)
    d["EarlyChurn"] = d["Churned"] & (d["TenureMonths"] < 6)
    d["EngagementBand"] = pd.cut(d["EngagementScore"], [-1, 20, 40, 60, 80, 100], labels=ENG_LABELS).astype(str)
    d["MonthlyValue"] = d["SubscriptionType"].map(MONTHLY_VALUE)
    d["JoinMonth"] = d["JoinDate"].dt.to_period("M").dt.to_timestamp().dt.strftime("%Y-%m-%d")
    d["CancelMonth"] = d["CancelDate"].dt.to_period("M").dt.to_timestamp().dt.strftime("%Y-%m-%d").fillna("Active")
    # churn-model scores (produced offline by model/train_model.py)
    sc = HERE / "model" / "scores.csv"
    if sc.exists():
        s = pd.read_csv(sc)
        d = d.merge(s, on="CustomerID", how="left")
    else:
        d["RiskScore"] = np.nan
    d["RiskBand"] = pd.cut(d["RiskScore"], [-0.01, 0.35, 0.6, 1.01], labels=["Low risk", "Medium risk", "High risk"]).astype(str).replace("nan", "Not scored")
    quality["clean_rows"] = len(d)
    return d, quality


DF, QUALITY = load()
MODEL = json.loads((HERE / "model" / "metrics.json").read_text()) if (HERE / "model" / "metrics.json").exists() else {}
COEFS = pd.read_csv(HERE / "model" / "coefficients.csv") if (HERE / "model" / "coefficients.csv").exists() else pd.DataFrame()
SUB_TYPES = ["Monthly", "Quarterly", "Annual"]
LOCATIONS = sorted([l for l in DF["Location"].unique() if l != "Unknown"]) + ["Unknown"]
MIN_DATE, MAX_DATE = DF["JoinDate"].min().date(), DF["JoinDate"].max().date()
MONTHS = pd.period_range("2024-01", "2026-11", freq="M")

DIMS = {"AgeGroup": "AgeGroup", "Location": "Location", "SubscriptionType": "SubscriptionType", "Gender": "Gender",
        "PaymentMode": "PaymentMode", "EngagementBand": "EngagementBand", "Status": "Status",
        "TenureBand": "TenureBand", "RiskBand": "RiskBand", "JoinMonth": "JoinMonth", "CancelMonth": "CancelMonth"}
DIM_LABELS = {"AgeGroup": "Age", "Location": "Location", "SubscriptionType": "Plan", "Gender": "Gender",
              "PaymentMode": "Payment", "EngagementBand": "Engagement", "Status": "Status", "TenureBand": "Tenure",
              "RiskBand": "Risk", "JoinMonth": "Joined", "CancelMonth": "Cancelled"}
MONTH_DIMS = ("JoinMonth", "CancelMonth")


def filtered(start=None, end=None, subs=None, locs=None):
    d = DF
    if start:
        d = d[d["JoinDate"] >= pd.Timestamp(start)]
    if end:
        d = d[d["JoinDate"] <= pd.Timestamp(end)]
    if subs:
        d = d[d["SubscriptionType"].isin(subs)]
    if locs:
        d = d[d["Location"].isin(locs)]
    return d


def apply_xf(d, xf, exclude=()):
    for dim, vals in (xf or {}).items():
        if dim in exclude or not vals or dim not in DIMS:
            continue
        d = d[d[DIMS[dim]].astype(str).isin([str(v) for v in vals])]
    return d


def monthly_churn(d):
    """Active at start of month, cancellations, new joins and churn rate for each month."""
    out = []
    jd, cd = d["JoinDate"].values, d["CancelDate"].values
    for m in MONTHS:
        s, e = np.datetime64(m.start_time), np.datetime64(m.end_time)
        active = int(((jd < s) & (np.isnat(cd) | (cd >= s))).sum())
        canc = int(((cd >= s) & (cd <= e)).sum())
        joins = int(((jd >= s) & (jd <= e)).sum())
        out.append({"Month": m.start_time, "Active": active, "Cancellations": canc, "NewSubscribers": joins,
                    "ChurnRate": 100 * canc / active if active else np.nan})
    return pd.DataFrame(out)


def churn_rate(d):
    return 100 * d["Churned"].mean() if len(d) else 0.0


def kpis(d):
    mc = monthly_churn(d)
    last12, prev12 = mc.tail(12), mc.iloc[-24:-12]
    rate = lambda t: 100 * t["Cancellations"].sum() / t["Active"].sum() if t["Active"].sum() else 0
    ch, ac = d[d["Churned"]], d[~d["Churned"]]
    lost12 = d[(d["CancelDate"] > END - pd.DateOffset(months=12))]
    early = ch[ch["TenureMonths"] < 6]
    return {
        "customers": len(d), "active": len(ac), "churned": len(ch),
        "churn_pct": churn_rate(d),
        "monthly_churn_12m": rate(last12), "monthly_churn_prev": rate(prev12),
        "clv_all": d["TotalSpent"].mean() if len(d) else 0,
        "clv_churned": ch["TotalSpent"].mean() if len(ch) else 0,
        "clv_active": ac["TotalSpent"].mean() if len(ac) else 0,
        "duration": d["TenureMonths"].mean() if len(d) else 0,
        "duration_churned": ch["TenureMonths"].mean() if len(ch) else 0,
        "early_share": 100 * len(early) / len(ch) if len(ch) else 0,
        "engagement": d["EngagementScore"].mean() if len(d) else 0,
        "engaged_pct": 100 * (d["EngagementScore"] > 60).mean() if len(d) else 0,
        "lost_mrr_12m": lost12["MonthlyValue"].sum(),
        "lost_arr_12m": lost12["MonthlyValue"].sum() * 12,
        "early_shortfall": ((6 - early["TenureMonths"]).clip(lower=0) * early["MonthlyValue"]).sum(),
        "mrr_active": ac["MonthlyValue"].sum(),
    }
