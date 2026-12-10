"""Load, clean and filter the FashionWave sales data."""
from pathlib import Path
import pandas as pd

DATA_PATH = Path(__file__).parent / "data" / "fashionwave_sales.csv"
POLICY_MAX_DISCOUNT = 30
DAY_ORDER = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def load_data():
    raw = pd.read_csv(DATA_PATH, parse_dates=["Date"])
    quality = {
        "raw_rows": len(raw),
        "duplicates": int(raw.duplicated().sum()),
        "missing_discount": int(raw["Discount"].isna().sum()),
        "missing_customer": int(raw["CustomerType"].isna().sum()),
    }
    df = raw.drop_duplicates().copy()
    # Assumption: a blank discount means no discount was recorded
    df["Discount"] = df["Discount"].fillna(0)
    df["CustomerType"] = df["CustomerType"].fillna("Unknown")
    df["StoreID"] = df["StoreID"].astype(str)

    df["GrossSales"] = df["Quantity"] * df["UnitPrice"]
    df["Revenue"] = df["GrossSales"] * (1 - df["Discount"] / 100)
    df["Cost"] = df["Quantity"] * df["CostPerUnit"]
    df["Profit"] = df["Revenue"] - df["Cost"]
    df["Day"] = df["Date"].dt.normalize()
    df["DayName"] = pd.Categorical(df["Date"].dt.day_name(), categories=DAY_ORDER, ordered=True)
    df["DayType"] = df["Date"].dt.dayofweek.map(lambda d: "Weekend" if d >= 5 else "Weekday")
    df["Month"] = df["Date"].dt.to_period("M").dt.to_timestamp()
    df["Week"] = df["Date"].dt.to_period("W").dt.start_time
    df["DiscountBand"] = pd.cut(
        df["Discount"], [-1, 0, 10, 20, 30, 100],
        labels=["No discount", "1-10%", "11-20%", "21-30%", ">30% (breach)"],
    )
    df["PolicyBreach"] = df["Discount"] > POLICY_MAX_DISCOUNT
    quality["clean_rows"] = len(df)
    quality["policy_breaches"] = int(df["PolicyBreach"].sum())
    return df, quality


DF, QUALITY = load_data()
STORES = sorted(DF["StoreID"].unique())
CATEGORIES = sorted(DF["Category"].unique())
MIN_DATE, MAX_DATE = DF["Day"].min().date(), DF["Day"].max().date()


def filtered(start=None, end=None, stores=None, categories=None):
    d = DF
    if start:
        d = d[d["Day"] >= pd.Timestamp(start)]
    if end:
        d = d[d["Day"] <= pd.Timestamp(end)]
    if stores:
        d = d[d["StoreID"].isin(stores)]
    if categories:
        d = d[d["Category"].isin(categories)]
    return d


def margin(profit, revenue):
    return 100 * profit / revenue if revenue else 0.0


def avg_daily_sales(d):
    """Average revenue per calendar day, split by Weekday/Weekend."""
    daily = d.groupby(["Day", "DayType"], observed=True)["Revenue"].sum().reset_index()
    return daily.groupby("DayType")["Revenue"].mean()


def kpis(d):
    rev, prof = d["Revenue"].sum(), d["Profit"].sum()
    inv = d["InvoiceNo"].nunique()
    ads = avg_daily_sales(d)
    weeks = d.groupby(["StoreID", "Week"])["Revenue"].sum()
    disc = d[d["Discount"] > 0]
    nodisc = d[d["Discount"] == 0]
    return {
        "revenue": rev,
        "profit": prof,
        "margin": margin(prof, rev),
        "aov": rev / inv if inv else 0,
        "units": int(d["Quantity"].sum()),
        "invoices": inv,
        "weekly_store_sales": weeks.mean() if len(weeks) else 0,
        "wk_ratio": (ads.get("Weekend", 0) / ads.get("Weekday", 1)) if len(ads) else 0,
        "discount_impact": margin(nodisc["Profit"].sum(), nodisc["Revenue"].sum())
        - margin(disc["Profit"].sum(), disc["Revenue"].sum()),
    }
