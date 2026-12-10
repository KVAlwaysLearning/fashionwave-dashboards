"""Small helpers shared by the Boxify pages."""
import pandas as pd
from common.ui import xchart, NEON, PALETTE
from Boxify.data import filtered, apply_xf, ENG_LABELS, TENURE_LABELS, AGE_LABELS

STATUS_COLORS = {"Active": "#39FF14", "Churned": "#FF4F6D"}
PLAN_COLORS = {"Monthly": "#FF4F6D", "Quarterly": "#F5E50A", "Annual": "#39FF14"}
RISK_COLORS = {"High risk": "#FF4F6D", "Medium risk": "#F5E50A", "Low risk": "#39FF14", "Not scored": "#7FA889"}
ORDER = {"EngagementBand": ENG_LABELS, "TenureBand": TENURE_LABELS, "AgeGroup": AGE_LABELS + ["Unknown"],
         "SubscriptionType": ["Monthly", "Quarterly", "Annual"], "RiskBand": ["High risk", "Medium risk", "Low risk"]}


def bx(fig, spec, idx, xf, width="half", height=340, legend=True):
    return xchart(fig, spec, idx, xf, width, height, legend, ftype="bxf")


def data(start, end, subs, locs, xf):
    base = filtered(start, end, subs, locs)
    return base, apply_xf(base, xf), (lambda *dims: apply_xf(base, xf, exclude=dims))


def rate_by(d, col, sort=None):
    g = d.groupby(col, observed=True).agg(Customers=("CustomerID", "size"), Churned=("Churned", "sum"),
                                          CLV=("TotalSpent", "mean"), Engagement=("EngagementScore", "mean"),
                                          Tenure=("TenureMonths", "mean")).reset_index()
    g["Churn rate %"] = 100 * g["Churned"] / g["Customers"]
    g[col] = g[col].astype(str)
    if col in ORDER:
        order = [o for o in ORDER[col] if o in set(g[col])]
        g[col] = pd.Categorical(g[col], categories=order, ordered=True)
        g = g.sort_values(col)
        g[col] = g[col].astype(str)
    elif sort:
        g = g.sort_values("Churn rate %", ascending=sort == "asc")
    return g
