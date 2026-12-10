"""Generate the synthetic ToyJoy weekly inventory dataset (Dec 2023 – Nov 2026, 3 years).

One row per product, store and week (week ending Sunday). Weekly demand follows category seasonality
(Diwali, Christmas & New Year, summer holidays, Children's Day, back-to-school dip), store size and a
product trend (two fads fading, two lines growing). Stock is simulated with the *current* replenishment
policy: a flat reorder point and order quantity set from year-1 average demand, plus a September
holiday pre-buy based on last year's holiday sales. Sales = min(demand, stock on hand), so stockouts
cut sales. A few stock counts are blank and some category labels are inconsistent, for cleaning practice.
"""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(7)
OUT = Path(__file__).parent / "toyjoy_inventory.csv"
WEEKS = pd.date_range("2023-12-03", "2026-11-29", freq="W-SUN")
LEAD = 2  # weeks from order to arrival

# name, category, base weekly demand (per average store), price, yearly trend, holiday over-buy factor (Sep 2025)
PRODUCTS = [
    ("Galaxy Rangers Action Figure", "Action Figures", 6, 899, .25, 1.0),
    ("Turbo Spinner Battle Tops", "Action Figures", 9, 499, -.45, 1.0),
    ("Dino Rescue Squad Set", "Action Figures", 5, 1299, .05, 1.0),
    ("Robo Warrior Transformer", "Action Figures", 4, 1799, .00, 1.6),
    ("Superhero Mini Figures (6-pack)", "Action Figures", 7, 599, .05, 1.0),
    ("Ninja Masters Figure", "Action Figures", 3, 749, -.10, 1.0),
    ("Space Explorer Astronaut", "Action Figures", 3, 999, .08, 1.0),
    ("Monster Truck Hero Set", "Action Figures", 4, 1499, .03, 1.0),
    ("India Map Floor Puzzle", "Puzzles", 4, 699, .05, 1.0),
    ("3D STEM Robot Puzzle", "Puzzles", 3, 1199, .40, 1.0),
    ("Wildlife 500-Piece Jigsaw", "Puzzles", 5, 499, .02, 1.0),
    ("Alphabet Wooden Puzzle", "Puzzles", 6, 349, .00, 1.0),
    ("Solar System 1000-Piece Jigsaw", "Puzzles", 2, 899, -.05, 1.7),
    ("Brain Teaser Cube Set", "Puzzles", 4, 399, .06, 1.0),
    ("Taj Mahal 3D Puzzle", "Puzzles", 2, 1099, .00, 1.0),
    ("Magnetic Shapes Puzzle", "Puzzles", 3, 599, .10, 1.0),
    ("Princess Castle Doll Set", "Dolls", 3, 2499, -.05, 1.8),
    ("Glitter Unicorn Doll", "Dolls", 8, 799, -.35, 1.0),
    ("Fashion Doll with Wardrobe", "Dolls", 5, 1499, .04, 1.0),
    ("Baby Care Doll", "Dolls", 4, 999, .03, 1.0),
    ("Traditional Saree Doll", "Dolls", 3, 899, .12, 1.0),
    ("Doll House Furniture Kit", "Dolls", 2, 1999, .00, 1.0),
    ("Mini Doll Collectibles", "Dolls", 7, 299, .08, 1.0),
    ("Rag Doll Classic", "Dolls", 2, 599, -.08, 1.0),
    ("Cricket Strategy Board Game", "Board Games", 3, 1199, .35, 1.0),
    ("Classic Chess Deluxe", "Board Games", 3, 1499, .00, 1.7),
    ("Business Tycoon Board Game", "Board Games", 5, 999, .05, 1.0),
    ("Ludo & Snakes 2-in-1", "Board Games", 7, 399, .02, 1.0),
    ("Word Builder Game", "Board Games", 3, 799, .04, 1.0),
    ("Carrom Board Junior", "Board Games", 3, 2299, .03, 1.0),
    ("Family Quiz Night", "Board Games", 2, 899, .06, 1.0),
    ("Treasure Hunt Adventure", "Board Games", 3, 699, -.05, 1.0),
]
STORES = {"S01-Mumbai": 1.2, "S02-Delhi": 1.2, "S03-Bengaluru": 1.0, "S04-Pune": 0.7, "S05-Hyderabad": 0.8, "ONL-Online": 2.2}
DIWALI = {2023: "2023-11-12", 2024: "2024-11-01", 2025: "2025-10-21", 2026: "2026-11-08"}
SEASON_MULT = {  # by category: Action Figures, Puzzles, Dolls, Board Games
    "Diwali": (3.0, 1.8, 2.8, 2.2), "Christmas & New Year": (2.2, 2.0, 2.0, 2.4), "Summer Holidays": (1.3, 1.9, 1.2, 1.8),
    "Children's Day": (1.5, 1.4, 1.5, 1.4), "Back to School": (0.7, 0.8, 0.7, 0.7), "Regular": (1, 1, 1, 1)}
CATS = ["Action Figures", "Puzzles", "Dolls", "Board Games"]


def season(w):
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


SEASONS = [season(w) for w in WEEKS]
t_years = np.array([(w - WEEKS[0]).days / 365.25 for w in WEEKS])
rows = []
for pid, (name, cat, base, price, trend, overbuy) in enumerate(PRODUCTS, start=1):
    ci = CATS.index(cat)
    smult = np.array([SEASON_MULT[s][ci] for s in SEASONS])
    for store, sw in STORES.items():
        online_growth = 1 + (.20 * t_years if store.startswith("ONL") else 0)
        mean = base * sw * smult * np.maximum((1 + trend) ** t_years, .15) * online_growth * rng.lognormal(0, .05)
        demand = rng.poisson(mean * rng.lognormal(0, .2, len(mean)))  # week-to-week noise on top of Poisson
        # current policy: flat ROP / order qty from year-1 non-holiday average
        y1 = (t_years < 1) & (np.array(SEASONS) == "Regular")
        avg = max(demand[y1].mean(), .5)
        rop, q = int(np.ceil(avg * (LEAD + 1))), int(np.ceil(avg * 8))   # supplier MOQ: ~8 weeks per order
        stock, pipeline = int(avg * 6), {}
        for i, w in enumerate(WEEKS):
            stock += pipeline.pop(i, 0)
            sold = int(min(demand[i], stock)); stock -= sold
            on_order = sum(pipeline.values())
            if stock + on_order <= rop:
                pipeline[i + LEAD] = pipeline.get(i + LEAD, 0) + q
            if w.month == 9 and w.day <= 7:  # holiday pre-buy from last year's Sep–Jan sales
                last = [r["UnitsSold"] for r in rows[-52:]] if i >= 52 else []
                hol = sum(last[:22]) if last else avg * 22 * 1.6
                factor = overbuy if w.year == 2025 else 1.0
                pipeline[i + 3] = pipeline.get(i + 3, 0) + int(max(hol * 1.15 * factor - stock, 0))
            yr = (w - pd.Timestamp("2023-04-01")).days // 365
            up = round(price * 1.04 ** yr / 10) * 10 - 1
            rows.append(dict(ProductID=f"TJ-{pid:03d}", ProductName=name, Category=cat, StoreID=store, Date=w,
                             UnitsSold=sold, UnitsInStock=stock, UnitCost=round(up * rng.uniform(.52, .58) if i == 0 else 0, 2),
                             UnitPrice=up, Season=SEASONS[i]))
        # keep one unit cost per product-store-year
        block = rows[-len(WEEKS):]
        ratio = rng.uniform(.52, .58)
        for r in block:
            r["UnitCost"] = round(r["UnitPrice"] * ratio, 2)

d = pd.DataFrame(rows)
# messy bits: blank stock counts, inconsistent category labels, a few duplicate rows
blank = rng.choice(len(d), int(len(d) * .012), replace=False)
d["UnitsInStock"] = d["UnitsInStock"].astype("Int64"); d.loc[blank, "UnitsInStock"] = pd.NA
variants = {"Action Figures": ["action figures", "Action Figure", "ACTION FIGURES"], "Puzzles": ["puzzles", "Puzzle", "PUZZLES "],
            "Dolls": ["dolls", "Doll", "DOLLS"], "Board Games": ["board games", "Boardgames", "Board Game"]}
bad = rng.choice(len(d), int(len(d) * .02), replace=False)
d.loc[bad, "Category"] = [rng.choice(variants[c]) for c in d.loc[bad, "Category"]]
d = pd.concat([d, d.sample(25, random_state=1)]).sort_values(["Date", "StoreID", "ProductID"]).reset_index(drop=True)
d.to_csv(OUT, index=False, date_format="%Y-%m-%d")
print(len(d), "rows written to", OUT)
