"""Shared helpers for the TastyBites pages."""
import numpy as np
import pandas as pd
from common.ui import xchart
from TastyBites.data import filtered, apply_xf, price_test, discount_response, BANDS

CAT_COLORS = {"Beverages": "#00D1FF", "Snacks": "#F5E50A", "Meals": "#39FF14"}
QUAD_COLORS = {"Stars": "#39FF14", "Hidden gems": "#00D1FF", "Volume traps": "#FF4F6D", "Underperformers": "#FF8A3D"}


def tb(fig, spec, idx, xf, width="half", height=340, legend=True):
    return xchart(fig, spec, idx, xf, width, height, legend, ftype="tbf")


def data(start, end, cats, prods, xf):
    base = filtered(start, end, cats, prods)
    return base, apply_xf(base, xf), (lambda *dims: apply_xf(base, xf, exclude=dims))


def order_bands(df, col="DiscountBand"):
    df[col] = pd.Categorical(df[col], [b for b in BANDS if b in set(df[col])], ordered=True)
    return df.sort_values(col).assign(**{col: lambda x: x[col].astype(str)})


def sensitivity_table():
    """Price sensitivity per product from the price-revision test and the discount response."""
    pt = price_test()[["ProductName", "Price before", "Price after", "Price change %", "Volume vs trend %", "Elasticity"]]
    dr = discount_response()[["ProductName", "Discount uplift %"]]
    t = pt.merge(dr, on="ProductName", how="outer")
    revised = t["Price change %"] > 0.5
    sens = np.where(revised, t["Elasticity"] < -0.8, t["Discount uplift %"] > 10)
    t["Sensitivity"] = np.where(sens, "Price-sensitive", "Low sensitivity")
    t["Evidence"] = np.where(revised, "Price revision Dec 2025", "Response to discounts")
    # elasticity to use for what-if: measured where available, else -0.3 (low) / -2.0 (sensitive)
    t["Elasticity used"] = np.where(revised, t["Elasticity"], np.where(sens, -2.0, -0.3))
    return t
