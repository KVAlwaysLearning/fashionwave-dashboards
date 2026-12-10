"""Load, clean and enrich TastyBites order lines; product profitability, discount and pricing helpers."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
DATA_PATH = HERE / "data" / "tastybites_orders.csv"
POLICY_MAX_DISCOUNT = 25
REVISION = pd.Timestamp("2025-12-01")       # menu price revision seen in the data
BANDS = ["No discount", "1–10%", "11–20%", "21–25%", ">25% (breach)"]
QUADRANTS = ["Stars", "Volume traps", "Hidden gems", "Underperformers"]


def clean_category(c):
    c = str(c).strip().lower()
    return "Beverages" if c.startswith("bev") else "Snacks" if c.startswith("snack") else "Meals" if c.startswith("meal") else "Unknown"


def load():
    raw = pd.read_csv(DATA_PATH, parse_dates=["OrderDate"])
    valid = {"Beverages", "Snacks", "Meals"}
    q = {"raw_rows": len(raw), "duplicates": int(raw.duplicated().sum()),
         "missing_discount": int(raw["Discount"].isna().sum()),
         "bad_category": int((~raw["Category"].isin(valid)).sum()),
         "bad_category_labels": sorted(raw.loc[~raw["Category"].isin(valid), "Category"].unique().tolist())}
    d = raw.drop_duplicates().copy()
    d["Category"] = d["Category"].map(clean_category)
    d["Discount"] = d["Discount"].fillna(0)            # blank = no discount recorded
    d["GrossSales"] = d["Quantity"] * d["UnitPrice"]
    d["Revenue"] = d["GrossSales"] * (1 - d["Discount"] / 100)
    d["Cost"] = d["Quantity"] * d["CostPerUnit"]
    d["Profit"] = d["Revenue"] - d["Cost"]
    d["DiscountGiven"] = d["GrossSales"] - d["Revenue"]  # = profit lost to discounts (cost unchanged)
    d["Day"] = d["OrderDate"].dt.normalize()
    d["Month"] = d["OrderDate"].dt.to_period("M").dt.to_timestamp()
    d["MonthKey"] = d["Month"].dt.strftime("%Y-%m-%d")
    d["DayType"] = np.where(d["OrderDate"].dt.dayofweek >= 5, "Weekend", "Weekday")
    d["DiscountBand"] = pd.cut(d["Discount"], [-1, 0, 10, 20, 25, 100], labels=BANDS).astype(str)
    d["PolicyBreach"] = d["Discount"] > POLICY_MAX_DISCOUNT
    d["Period"] = np.where(d["OrderDate"] >= REVISION, "After revision", "Before revision")
    # product quadrant on the full data: units share vs margin
    p = d.groupby("ProductName").agg(U=("Quantity", "sum"), R=("Revenue", "sum"), P=("Profit", "sum"))
    p["m"] = 100 * p["P"] / p["R"]
    hi_u, hi_m = p["U"] > p["U"].median(), p["m"] > 100 * p["P"].sum() / p["R"].sum()
    quad = pd.Series(np.select([hi_u & hi_m, hi_u & ~hi_m, ~hi_u & hi_m], QUADRANTS[:3], QUADRANTS[3]), index=p.index)
    d["Quadrant"] = d["ProductName"].map(quad)
    q["clean_rows"] = len(d)
    q["policy_breaches"] = int(d["PolicyBreach"].sum())
    return d, q


DF, QUALITY = load()
CATEGORIES = ["Beverages", "Snacks", "Meals"]
PRODUCTS = sorted(DF["ProductName"].unique())
MIN_DATE, MAX_DATE = DF["Day"].min().date(), DF["Day"].max().date()

DIMS = {"Month": "MonthKey", "Category": "Category", "ProductName": "ProductName", "DiscountBand": "DiscountBand",
        "CustomerType": "CustomerType", "PaymentMode": "PaymentMode", "DayType": "DayType", "Quadrant": "Quadrant"}
DIM_LABELS = {"Month": "Month", "Category": "Category", "ProductName": "Product", "DiscountBand": "Discount",
              "CustomerType": "Customer", "PaymentMode": "Payment", "DayType": "Day type", "Quadrant": "Product group"}


def filtered(start=None, end=None, cats=None, prods=None):
    d = DF
    if start:
        d = d[d["Day"] >= pd.Timestamp(start)]
    if end:
        d = d[d["Day"] <= pd.Timestamp(end)]
    if cats:
        d = d[d["Category"].isin(cats)]
    if prods:
        d = d[d["ProductName"].isin(prods)]
    return d


def apply_xf(d, xf, exclude=()):
    for dim, vals in (xf or {}).items():
        if dim in exclude or not vals or dim not in DIMS:
            continue
        d = d[d[DIMS[dim]].astype(str).isin([str(v) for v in vals])]
    return d


def margin(p, r):
    return 100 * p / r if r else 0.0


def by_product(d):
    p = d.groupby(["ProductName", "Category", "Quadrant"]).agg(
        Revenue=("Revenue", "sum"), Profit=("Profit", "sum"), Units=("Quantity", "sum"),
        Orders=("OrderID", "nunique"), DiscountGiven=("DiscountGiven", "sum"), AvgDiscount=("Discount", "mean"),
        Price=("UnitPrice", "mean")).reset_index()
    p["Margin %"] = 100 * p["Profit"] / p["Revenue"]
    p["Profit share %"] = 100 * p["Profit"] / p["Profit"].sum() if p["Profit"].sum() else 0
    p["Units share %"] = 100 * p["Units"] / p["Units"].sum() if p["Units"].sum() else 0
    p["Revenue share %"] = 100 * p["Revenue"] / p["Revenue"].sum() if p["Revenue"].sum() else 0
    return p


def kpis(d):
    rev, prof = d["Revenue"].sum(), d["Profit"].sum()
    orders = d["OrderID"].nunique()
    gross_m = margin(d["GrossSales"].sum() - d["Cost"].sum(), d["GrossSales"].sum())
    return {"revenue": rev, "profit": prof, "margin": margin(prof, rev), "units": int(d["Quantity"].sum()),
            "orders": orders, "aov": rev / orders if orders else 0, "discount_given": d["DiscountGiven"].sum(),
            "margin_before_discount": gross_m, "breaches": int(d["PolicyBreach"].sum()),
            "discounted_share": 100 * d.loc[d["Discount"] > 0, "Revenue"].sum() / rev if rev else 0}


def price_test(d=None):
    """Volume response to the Dec-2025 price revision: each product's growth vs the median growth of unchanged products."""
    d = DF if d is None else d
    g = d.groupby(["ProductName", "Period"]).agg(Units=("Quantity", "sum"), Price=("UnitPrice", "mean")).unstack()
    if ("Units", "Before revision") not in g or ("Units", "After revision") not in g:
        return pd.DataFrame()
    days_b = (REVISION - pd.Timestamp(MIN_DATE)).days or 1
    days_a = (pd.Timestamp(MAX_DATE) - REVISION).days + 1
    t = pd.DataFrame({
        "Price before": g[("Price", "Before revision")], "Price after": g[("Price", "After revision")],
        "Units/day before": g[("Units", "Before revision")] / days_b, "Units/day after": g[("Units", "After revision")] / days_a})
    t["Price change %"] = 100 * (t["Price after"] / t["Price before"] - 1)
    t["Volume change %"] = 100 * (t["Units/day after"] / t["Units/day before"] - 1)
    base = t.loc[t["Price change %"].abs() < 0.5, "Volume change %"].median()
    t["Baseline growth %"] = base
    t["Volume vs trend %"] = t["Volume change %"] - base
    t["Elasticity"] = np.where(t["Price change %"] > 0.5, t["Volume vs trend %"] / t["Price change %"], np.nan)
    return t.reset_index()


def discount_response(d=None):
    """Units per order line at 15%+ discount vs full price: a proxy for price sensitivity of unrevised items."""
    d = DF if d is None else d
    full = d[d["Discount"] == 0].groupby("ProductName")["Quantity"].mean()
    deep = d[d["Discount"] >= 15].groupby("ProductName")["Quantity"].mean()
    out = pd.DataFrame({"Units/line full price": full, "Units/line 15%+ off": deep})
    out["Discount uplift %"] = 100 * (out["Units/line 15%+ off"] / out["Units/line full price"] - 1)
    return out.reset_index()
