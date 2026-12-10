"""Load, clean and enrich ToyJoy weekly inventory data; lost sales, forecasting and reorder-policy simulation."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).parent
DATA_PATH = HERE / "data" / "toyjoy_inventory.csv"
CATEGORIES = ["Action Figures", "Puzzles", "Dolls", "Board Games"]
SEASONS = ["Diwali", "Christmas & New Year", "Children's Day", "Summer Holidays", "Back to School", "Regular"]
YEARS = ["Year 1 (Dec 23–Nov 24)", "Year 2 (Dec 24–Nov 25)", "Year 3 (Dec 25–Nov 26)"]
LEAD_WEEKS = 2                # supplier lead time
CARRY_RATE = 0.25             # yearly holding cost as share of inventory value
CAPACITY = {"S01-Mumbai": 6000, "S02-Delhi": 6000, "S03-Bengaluru": 5000, "S04-Pune": 3500, "S05-Hyderabad": 4000, "ONL-Online": 15000}  # units
DIWALI = {2023: "2023-11-12", 2024: "2024-11-01", 2025: "2025-10-21", 2026: "2026-11-08", 2027: "2027-10-29"}


def season_of(w):
    d = pd.Timestamp(DIWALI[w.year])
    if d - pd.Timedelta(days=21) <= w <= d + pd.Timedelta(days=7):
        return "Diwali"
    if (w.month == 12 and w.day >= 15) or (w.month == 1 and w.day <= 7):
        return "Christmas & New Year"
    if w.month == 11 and 10 <= w.day <= 16:
        return "Children's Day"
    if (w.month == 4 and w.day >= 15) or w.month == 5 or (w.month == 6 and w.day <= 10):
        return "Summer Holidays"
    if (w.month == 6 and w.day > 10) or (w.month == 7 and w.day <= 10):
        return "Back to School"
    return "Regular"


def clean_category(c):
    c = str(c).strip().lower().replace(" ", "")
    return ("Action Figures" if c.startswith("action") else "Puzzles" if c.startswith("puzzle") else
            "Dolls" if c.startswith("doll") else "Board Games" if c.startswith("board") else "Unknown")


def load():
    raw = pd.read_csv(DATA_PATH, parse_dates=["Date"])
    q = {"raw_rows": len(raw), "duplicates": int(raw.duplicated().sum()),
         "missing_stock": int(raw["UnitsInStock"].isna().sum()),
         "bad_category": int((~raw["Category"].isin(CATEGORIES)).sum()),
         "bad_category_labels": sorted(raw.loc[~raw["Category"].isin(CATEGORIES), "Category"].unique().tolist())}
    d = raw.drop_duplicates().copy()
    d["Category"] = d["Category"].map(clean_category)
    d = d.sort_values(["ProductID", "StoreID", "Date"]).reset_index(drop=True)
    # missing stock counts: interpolate within each product-store series (linear between neighbouring weeks)
    d["StockImputed"] = d["UnitsInStock"].isna()
    d["UnitsInStock"] = (d.groupby(["ProductID", "StoreID"])["UnitsInStock"]
                         .transform(lambda s: s.astype(float).interpolate(limit_direction="both")).round())
    d["Revenue"] = d["UnitsSold"] * d["UnitPrice"]
    d["COGS"] = d["UnitsSold"] * d["UnitCost"]
    d["GrossProfit"] = d["Revenue"] - d["COGS"]
    d["StockValue"] = d["UnitsInStock"] * d["UnitCost"]
    d["Stockout"] = d["UnitsInStock"] <= 0
    d["Month"] = d["Date"].dt.to_period("M").dt.to_timestamp()
    d["MonthKey"] = d["Month"].dt.strftime("%Y-%m-%d")
    d["MonthName"] = d["Date"].dt.strftime("%b")
    yi = ((d["Date"] - pd.Timestamp("2023-12-01")).dt.days // 365).clip(0, 2)
    d["Year"] = yi.map(dict(enumerate(YEARS)))
    d["Channel"] = np.where(d["StoreID"].str.startswith("ONL"), "Online", "Retail")
    # --- lost sales: a stockout week sells less than demand. Expected demand = average sales in the
    # in-stock weeks of the same product, store, season and year (falls back to product-store-season).
    ins = d[~d["Stockout"]]
    m1 = ins.groupby(["ProductID", "StoreID", "Season", "Year"])["UnitsSold"].mean()
    m2 = ins.groupby(["ProductID", "StoreID", "Season"])["UnitsSold"].mean()
    k1 = pd.MultiIndex.from_frame(d[["ProductID", "StoreID", "Season", "Year"]])
    k2 = pd.MultiIndex.from_frame(d[["ProductID", "StoreID", "Season"]])
    exp = pd.Series(m1.reindex(k1).values, index=d.index).fillna(pd.Series(m2.reindex(k2).values, index=d.index))
    d["LostUnits"] = np.where(d["Stockout"], np.maximum(exp.fillna(0) - d["UnitsSold"], 0), 0).round(1)
    d["LostRevenue"] = d["LostUnits"] * d["UnitPrice"]
    d["LostProfit"] = d["LostUnits"] * (d["UnitPrice"] - d["UnitCost"])
    d["Demand"] = d["UnitsSold"] + d["LostUnits"]
    q["clean_rows"] = len(d)
    q["stockout_rows"] = int(d["Stockout"].sum())
    return d, q


DF, QUALITY = load()
PRODUCTS = sorted(DF["ProductName"].unique())
STORES = sorted(DF["StoreID"].unique())
MIN_DATE, MAX_DATE = DF["Date"].min().date(), DF["Date"].max().date()
LAST = pd.Timestamp(MAX_DATE)
INFO = DF.drop_duplicates("ProductID").set_index("ProductID")[["ProductName", "Category"]]

DIMS = {"Month": "MonthKey", "Category": "Category", "Product": "ProductName", "Store": "StoreID", "Season": "Season",
        "Year": "Year", "Channel": "Channel", "MonthName": "MonthName", "Status": "Status"}
DIM_LABELS = {"Month": "Month", "Category": "Category", "Product": "Product", "Store": "Store", "Season": "Season",
              "Year": "Year", "Channel": "Channel", "MonthName": "Calendar month", "Status": "Stock status"}


def filtered(start=None, end=None, cats=None, stores=None):
    d = DF
    if start:
        d = d[d["Date"] >= pd.Timestamp(start)]
    if end:
        d = d[d["Date"] <= pd.Timestamp(end)]
    if cats:
        d = d[d["Category"].isin(cats)]
    if stores:
        d = d[d["StoreID"].isin(stores)]
    return d


def apply_xf(d, xf, exclude=()):
    for dim, vals in (xf or {}).items():
        if dim in exclude or not vals or dim not in DIMS:
            continue
        if dim == "Status":
            d = d[d["ProductName"].map(STATUS).isin(vals)]
            continue
        d = d[d[DIMS[dim]].astype(str).isin([str(v) for v in vals])]
    return d


def kpis(d):
    weeks = d["Date"].nunique() or 1
    avg_inv_units = d.groupby("Date")["UnitsInStock"].sum().mean()
    avg_inv_val = d.groupby("Date")["StockValue"].sum().mean()
    units = d["UnitsSold"].sum()
    return {"units": int(units), "revenue": d["Revenue"].sum(), "profit": d["GrossProfit"].sum(),
            "margin": 100 * d["GrossProfit"].sum() / d["Revenue"].sum() if d["Revenue"].sum() else 0,
            "avg_inv_units": avg_inv_units, "avg_inv_value": avg_inv_val,
            "turnover": (units * 52 / weeks) / avg_inv_units if avg_inv_units else 0,       # yearly
            "weeks_cover": avg_inv_units / (units / weeks) if units else 0,
            "stockout_rate": 100 * d["Stockout"].mean() if len(d) else 0,
            "lost_units": d["LostUnits"].sum(), "lost_revenue": d["LostRevenue"].sum(), "lost_profit": d["LostProfit"].sum(),
            "carry_cost": avg_inv_val * CARRY_RATE * weeks / 52, "weeks": weeks}


def by_product(d, extra=()):
    weeks = d["Date"].nunique() or 1
    keys = ["ProductID", "ProductName", "Category", *extra]
    inv = d.groupby(keys + ["Date"])[["UnitsInStock", "StockValue"]].sum().groupby(keys).mean()
    g = d.groupby(keys).agg(Units=("UnitsSold", "sum"), Revenue=("Revenue", "sum"), Profit=("GrossProfit", "sum"),
                            StockoutRate=("Stockout", "mean"), LostUnits=("LostUnits", "sum"), LostRevenue=("LostRevenue", "sum"),
                            Demand=("Demand", "sum"))
    g = g.join(inv.rename(columns={"UnitsInStock": "AvgStock", "StockValue": "AvgStockValue"})).reset_index()
    g["Stockout %"] = 100 * g.pop("StockoutRate")
    g["Turnover"] = (g["Units"] * 52 / weeks) / g["AvgStock"].replace(0, np.nan)
    g["Weeks of cover"] = g["AvgStock"] / (g["Units"] / weeks).replace(0, np.nan)
    g["Revenue share %"] = 100 * g["Revenue"] / g["Revenue"].sum()
    return g


# ---------------- forecasting ----------------
def season_factors(d):
    """Demand in each season relative to Regular weeks, per category (trend-neutral: ratios within each year)."""
    w = d.groupby(["Category", "Year", "Season"])["Demand"].mean().reset_index()
    reg = w[w["Season"] == "Regular"].set_index(["Category", "Year"])["Demand"]
    w["f"] = w["Demand"] / w.set_index(["Category", "Year"]).index.map(reg)
    return w.groupby(["Category", "Season"])["f"].mean()


def forecast(cutoff=None, horizon=26, hist=None):
    """Weekly demand forecast per product-store for `horizon` weeks after `cutoff`.

    Seasonal-index method: deseasonalised level = mean of demand ÷ season factor over the last 26 weeks;
    trend = growth of the deseasonalised level vs a year earlier (damped by half, capped at ±40%);
    forecast = level × (1 + trend × weeks ahead ÷ 52) × season factor of the target week.
    """
    h = DF if hist is None else hist
    cutoff = LAST if cutoff is None else pd.Timestamp(cutoff)
    h = h[h["Date"] <= cutoff]
    sf = season_factors(h)
    h = h.assign(f=pd.Series(sf.reindex(pd.MultiIndex.from_frame(h[["Category", "Season"]])).values, index=h.index))
    h = h.assign(des=h["Demand"] / h["f"])
    recent = h[h["Date"] > cutoff - pd.Timedelta(weeks=26)].groupby(["ProductID", "StoreID"])["des"].mean()
    prior = h[(h["Date"] > cutoff - pd.Timedelta(weeks=78)) & (h["Date"] <= cutoff - pd.Timedelta(weeks=52))] \
        .groupby(["ProductID", "StoreID"])["des"].mean()
    trend = ((recent / prior - 1) * 0.5).clip(-0.4, 0.4).reindex(recent.index).fillna(0)
    weeks = pd.date_range(cutoff + pd.Timedelta(days=7), periods=horizon, freq="W-SUN")
    seas = pd.Series([season_of(w) for w in weeks], index=weeks)
    base = pd.DataFrame({"level": recent, "trend": trend}).reset_index()
    base["Category"] = base["ProductID"].map(INFO["Category"])
    out = base.merge(pd.DataFrame({"Date": weeks, "Season": seas.values, "ahead": np.arange(1, horizon + 1)}), how="cross")
    out["f"] = sf.reindex(pd.MultiIndex.from_frame(out[["Category", "Season"]])).values
    out["Forecast"] = out["level"] * (1 + out["trend"] * out["ahead"] / 52) * out["f"]
    out["ProductName"] = out["ProductID"].map(INFO["ProductName"])
    return out


def backtest():
    """Forecast Year 3 (52 weeks) from Years 1–2 and compare with actual demand by month and category."""
    cut = pd.Timestamp("2025-11-30")
    f = forecast(cut, 52)
    f["Month"] = f["Date"].dt.to_period("M").dt.to_timestamp()
    a = DF[DF["Date"] > cut]
    fm = f.groupby(["Month", "Category"])["Forecast"].sum()
    am = a.groupby(["Month", "Category"])["Demand"].sum()
    t = pd.DataFrame({"Forecast": fm, "Actual": am}).dropna().reset_index()
    mape = 100 * (abs(t["Forecast"] - t["Actual"]) / t["Actual"]).mean()
    tot = t.groupby("Month")[["Forecast", "Actual"]].sum().reset_index()
    return t, tot, mape


# ---------------- reorder policy ----------------
def des_sigma(cut):
    """Week-to-week spread of deseasonalised demand over the 52 weeks before `cut`, per product-store."""
    prev = DF[(DF["Date"] <= cut) & (DF["Date"] > cut - pd.Timedelta(weeks=52))]
    sf = season_factors(DF[DF["Date"] <= cut])
    f = sf.reindex(pd.MultiIndex.from_frame(prev[["Category", "Season"]])).values
    return (prev["Demand"] / f).groupby([prev["ProductID"], prev["StoreID"]]).std()


def simulate(service=0.95, cover_weeks=4, year_start="2025-11-30"):
    """Replay Year 3 demand with a forecast-based seasonal reorder policy and compare with what actually happened.

    Recommended policy (reviewed weekly per product-store):
      reorder point = forecast demand over the lead time (+1 review week) + safety stock
      safety stock  = z(service) × σ(weekly forecast error) × √(lead time + 1)
      order up to   = reorder point + forecast demand for the next `cover_weeks` weeks
    Forecasts use only data before the year being replayed.
    """
    from statistics import NormalDist
    z = NormalDist().inv_cdf(service)
    cut = pd.Timestamp(year_start)
    act = DF[DF["Date"] > cut].sort_values("Date")
    weeks = sorted(act["Date"].unique()); W = len(weeks)
    f = forecast(cut, W + cover_weeks + LEAD_WEEKS + 2)
    keys = act[["ProductID", "StoreID"]].drop_duplicates().sort_values(["ProductID", "StoreID"])
    idx = pd.MultiIndex.from_frame(keys)
    fc = f.pivot_table(index=["ProductID", "StoreID"], columns="Date", values="Forecast").reindex(idx).values
    dem = act.pivot_table(index=["ProductID", "StoreID"], columns="Date", values="Demand").reindex(idx).values
    # forecast error spread from the backtest year before (Year 2): residual std of weekly demand vs its mean, by series
    sig = des_sigma(cut).reindex(idx).fillna(1).values
    fac = f.pivot_table(index=["ProductID", "StoreID"], columns="Date", values="f").reindex(idx).values
    start = DF[DF["Date"] == cut].set_index(["ProductID", "StoreID"])["UnitsInStock"].reindex(idx).fillna(0).values
    n = len(keys); stock = start.astype(float).copy(); pipe = np.zeros((n, W + LEAD_WEEKS + 2))
    sold = np.zeros((n, W)); end = np.zeros((n, W)); L = LEAD_WEEKS + 1
    ss_factor = z * np.sqrt(L)
    for t in range(W):
        stock += pipe[:, t]
        s = np.minimum(dem[:, t], stock); stock -= s; sold[:, t] = s; end[:, t] = stock
        lt = fc[:, t + 1:t + 1 + L].sum(1)
        rop = lt + ss_factor * sig * fac[:, t + 1:t + 1 + L].mean(1)
        position = stock + pipe[:, t + 1:].sum(1)
        upto = rop + fc[:, t + 1 + L:t + 1 + L + cover_weeks].sum(1)
        order = np.where(position <= rop, np.ceil(upto - position), 0)
        pipe[:, t + LEAD_WEEKS] += order
    cost = act.groupby(["ProductID", "StoreID"])["UnitCost"].mean().reindex(idx).values
    price = act.groupby(["ProductID", "StoreID"])["UnitPrice"].mean().reindex(idx).values
    rec = pd.DataFrame({"ProductID": keys["ProductID"].values, "StoreID": keys["StoreID"].values,
                        "Sold": sold.sum(1), "Lost": (dem - sold).sum(1), "StockoutRate": (end <= 0).mean(1),
                        "AvgStock": end.mean(1), "AvgStockValue": end.mean(1) * cost, "LostRevenue": (dem - sold).sum(1) * price,
                        "Revenue": sold.sum(1) * price})
    cur = act.groupby(["ProductID", "StoreID"]).agg(Sold=("UnitsSold", "sum"), Lost=("LostUnits", "sum"),
                                                     StockoutRate=("Stockout", "mean"), AvgStock=("UnitsInStock", "mean"),
                                                     AvgStockValue=("StockValue", "mean"), LostRevenue=("LostRevenue", "sum"),
                                                     Revenue=("Revenue", "sum")).reindex(idx).reset_index()
    peak_rec = pd.DataFrame(end, index=keys["StoreID"].values).groupby(level=0).sum().max(1)
    peak_cur = act.groupby(["StoreID", "Date"])["UnitsInStock"].sum().groupby(level=0).max()
    cap = pd.DataFrame({"Current peak": peak_cur, "Recommended peak": peak_rec, "Capacity": pd.Series(CAPACITY)})
    return cur, rec, cap


def policy_table(service=0.95, cover_weeks=4):
    """Recommended reorder point / order-up-to by product (summed over stores) for the next quarter vs the current flat rule."""
    from statistics import NormalDist
    z = NormalDist().inv_cdf(service)
    f = forecast(LAST, 13)
    sig = des_sigma(LAST)
    L = LEAD_WEEKS + 1
    g = f.groupby(["ProductID", "StoreID"])
    wk = g["Forecast"].mean()
    peak = g["Forecast"].max()
    t = pd.DataFrame({"Avg weekly forecast": wk, "Peak weekly forecast": peak, "sigma": sig.reindex(wk.index),
                      "fmean": g["f"].mean()}).fillna(1)
    t["Safety stock"] = z * t["sigma"] * t["fmean"] * np.sqrt(L)
    t["Reorder point (avg week)"] = t["Avg weekly forecast"] * L + t["Safety stock"]
    t["Reorder point (peak week)"] = t["Peak weekly forecast"] * L + t["Safety stock"]
    t["Order quantity"] = t["Avg weekly forecast"] * cover_weeks
    y1 = DF[(DF["Year"] == YEARS[0]) & (DF["Season"] == "Regular")].groupby(["ProductID", "StoreID"])["Demand"].mean()
    t["Current reorder point"] = np.ceil(y1.reindex(t.index).clip(lower=.5) * L)
    t["Current order qty"] = np.ceil(y1.reindex(t.index).clip(lower=.5) * 8)
    p = t.groupby(level=0).sum()
    p["Forecast next 13 wks"] = f.groupby("ProductID")["Forecast"].sum()
    p["Stock now"] = DF[DF["Date"] == LAST].groupby("ProductID")["UnitsInStock"].sum()
    p["ProductName"] = INFO["ProductName"]; p["Category"] = INFO["Category"]
    return p.reset_index()


def excess_table():
    """Stock on hand now vs forecast demand for the next 13 weeks (Dec–Feb, incl. Christmas) plus safety stock."""
    pt = policy_table()
    cost = DF[DF["Date"] == LAST].groupby("ProductID")["UnitCost"].mean()
    pt["Unit cost"] = pt["ProductID"].map(cost)
    pt["Needed"] = pt["Forecast next 13 wks"] + pt["Safety stock"]
    pt["Excess units"] = (pt["Stock now"] - pt["Needed"]).clip(lower=0).round()
    pt["Excess value"] = pt["Excess units"] * pt["Unit cost"]
    pt["Shortfall units"] = (pt["Needed"] - pt["Stock now"]).clip(lower=0).round()
    pt["Cover (weeks)"] = pt["Stock now"] / (pt["Forecast next 13 wks"] / 13)
    return pt


def post_holiday_excess(at="2026-01-25", weeks=13):
    """Stock on hand right after the last holiday season vs the demand that actually followed in the next 13 weeks."""
    at = pd.Timestamp(at)
    now = DF[DF["Date"] == at].groupby("ProductID").agg(Stock=("UnitsInStock", "sum"), Cost=("UnitCost", "mean"))
    nxt = DF[(DF["Date"] > at) & (DF["Date"] <= at + pd.Timedelta(weeks=weeks))].groupby("ProductID")["Demand"].sum()
    t = now.join(nxt.rename("Next 13 wks demand"))
    t["Excess units"] = (t["Stock"] - t["Next 13 wks demand"] * 1.25).clip(lower=0).round()   # keep 25% buffer
    t["Excess value"] = t["Excess units"] * t["Cost"]
    t["Stock value"] = t["Stock"] * t["Cost"]
    t["Cover (weeks)"] = t["Stock"] / (t["Next 13 wks demand"] / weeks)
    t["ProductName"] = INFO["ProductName"]; t["Category"] = INFO["Category"]
    return t.reset_index()


EXCESS = excess_table()
POST = post_holiday_excess()
_bp = by_product(DF)
_ex = EXCESS.set_index("ProductName")
STATUS = pd.Series(np.select(
    [(_ex["Cover (weeks)"] > 20) | (POST.set_index("ProductName")["Cover (weeks)"].reindex(_ex.index) > 20),
     _bp.set_index("ProductName")["Stockout %"].reindex(_ex.index) > 3.5],
    ["Overstocked", "Stockout-prone"], "Balanced"), index=_ex.index)
DF["Status"] = DF["ProductName"].map(STATUS)
