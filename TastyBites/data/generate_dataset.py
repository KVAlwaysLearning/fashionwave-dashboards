"""Generate tastybites_orders.csv: 2 years of food-delivery order lines (Dec 2024 - Nov 2026)."""
import numpy as np, pandas as pd
rng = np.random.default_rng(21)
START, END = pd.Timestamp("2024-12-01"), pd.Timestamp("2026-11-30")
REVISION = pd.Timestamp("2025-12-01")  # menu price revision date

# name, category, price, cost, popularity, elasticity, promo_intensity, price_change_at_revision
P = [
 ("Masala Chai","Beverages",39,15,3.2,-0.3,0.15,0.10), ("Cold Coffee","Beverages",149,48,1.6,-0.4,0.20,0.08),
 ("Fresh Lime Soda","Beverages",79,22,1.2,-0.6,0.15,0.0), ("Mango Lassi","Beverages",99,40,1.0,-0.7,0.20,0.0),
 ("Iced Tea","Beverages",119,36,0.8,-0.8,0.20,0.0), ("Cola (Can)","Beverages",60,44,2.4,-2.2,0.45,0.0),
 ("Filter Coffee","Beverages",59,20,1.1,-0.3,0.10,0.10), ("Hot Chocolate","Beverages",159,64,0.5,-1.0,0.25,0.0),
 ("Mineral Water","Beverages",25,15,1.8,-0.5,0.05,0.0), ("Virgin Mojito","Beverages",139,42,0.7,-0.6,0.20,0.07),
 ("Samosa (2 pc)","Snacks",49,24,2.0,-1.8,0.35,0.06), ("French Fries","Snacks",89,71,2.6,-2.0,0.55,0.0),
 ("Veg Puff","Snacks",39,23,1.0,-1.5,0.30,0.0), ("Paneer Tikka","Snacks",219,108,1.0,-0.4,0.25,0.08),
 ("Chicken Wings","Snacks",249,150,0.9,-0.9,0.30,0.0), ("Loaded Nachos","Snacks",169,70,0.7,-0.7,0.25,0.0),
 ("Spring Rolls","Snacks",149,70,0.8,-1.0,0.30,0.0), ("Garlic Bread","Snacks",129,48,1.1,-0.5,0.25,0.0),
 ("Onion Rings","Snacks",109,50,0.6,-1.2,0.30,0.0), ("Chocolate Brownie","Snacks",119,42,0.9,-0.4,0.20,0.08),
 ("Chicken Biryani","Meals",249,199,3.0,-0.35,0.65,0.06), ("Veg Biryani","Meals",199,118,1.6,-0.6,0.35,0.0),
 ("Butter Chicken Combo","Meals",329,212,1.4,-0.3,0.35,0.09), ("Paneer Butter Masala Combo","Meals",289,168,1.2,-0.5,0.35,0.0),
 ("Veg Burger","Meals",99,85,2.8,-2.1,0.60,0.12), ("Chicken Burger","Meals",159,118,1.5,-1.4,0.45,0.0),
 ("Margherita Pizza","Meals",249,120,1.3,-1.6,0.45,0.0), ("Farmhouse Pizza","Meals",349,182,0.9,-0.8,0.40,0.0),
 ("Hakka Noodles","Meals",179,84,1.2,-0.5,0.30,0.07), ("Veg Thali","Meals",229,162,1.1,-0.4,0.35,0.0),
]
cols = ["name","cat","price","cost","pop","elas","promo","chg"]
prod = pd.DataFrame(P, columns=cols)
prod["ProductID"] = [f"TB{101+i}" for i in range(len(prod))]
NEW_PRICE = {'Masala Chai': 42, 'Cold Coffee': 159, 'Filter Coffee': 65, 'Virgin Mojito': 149, 'Samosa (2 pc)': 52, 'Paneer Tikka': 239, 'Chocolate Brownie': 129, 'Chicken Biryani': 265, 'Butter Chicken Combo': 359, 'Veg Burger': 109, 'Hakka Noodles': 195}
prod["new_price"] = [NEW_PRICE.get(n, p) for n, p in zip(prod["name"], prod["price"])]
prod["chg"] = prod["new_price"] / prod["price"] - 1
idx = {n: i for i, n in enumerate(prod["name"])}

# companions for bundles (anchor -> [(companion, attach prob)])
COMP = {
 "Veg Burger": [("French Fries", .55), ("Cola (Can)", .45)], "Chicken Burger": [("French Fries", .50), ("Cola (Can)", .40)],
 "Chicken Biryani": [("Cola (Can)", .30), ("Mango Lassi", .20), ("Mineral Water", .15)],
 "Veg Biryani": [("Mango Lassi", .22), ("Cola (Can)", .2)], "Margherita Pizza": [("Garlic Bread", .40), ("Cola (Can)", .35)],
 "Farmhouse Pizza": [("Garlic Bread", .45), ("Cola (Can)", .30), ("Loaded Nachos", .12)],
 "Butter Chicken Combo": [("Mango Lassi", .18), ("Chocolate Brownie", .15)], "Paneer Butter Masala Combo": [("Fresh Lime Soda", .18), ("Chocolate Brownie", .12)],
 "Hakka Noodles": [("Spring Rolls", .35), ("Iced Tea", .15)], "Veg Thali": [("Fresh Lime Soda", .15)],
 "Samosa (2 pc)": [("Masala Chai", .55)], "Veg Puff": [("Masala Chai", .45), ("Filter Coffee", .15)],
 "Paneer Tikka": [("Virgin Mojito", .2)], "Chicken Wings": [("Cola (Can)", .3), ("Onion Rings", .15)],
 "Loaded Nachos": [("Iced Tea", .2)], "Cold Coffee": [("Chocolate Brownie", .3)],
}

def season(cat, d):
    m = d.month
    s = 1.0
    if cat == "Beverages" and m in (4, 5, 6): s *= 1.35
    if cat == "Beverages" and m in (12, 1): s *= 0.85
    if cat == "Snacks" and m in (7, 8, 9): s *= 1.3
    return s

days = pd.date_range(START, END, freq="D")
rows = []; oid = 700000
base_disc = np.array([0, 5, 10, 15, 20, 25])
for d in days:
    years = (d - START).days / 365
    wk = d.dayofweek >= 5
    fest = d.month in (10, 11)
    n_orders = rng.poisson(78 * (1 + 0.14 * years) * (1.32 if wk else 1.0) * (1.18 if fest else 1.0))
    after = d >= REVISION
    infl = 1 + 0.045 * years  # ingredient cost inflation
    w = prod["pop"].values * np.array([season(c, d) for c in prod["cat"]])
    if after:
        w = w * (1 + prod["chg"].values) ** prod["elas"].values
    w = w / w.sum()
    anchors = rng.choice(len(prod), size=n_orders, p=w)
    for a in anchors:
        oid += 1
        new = rng.random() < 0.34
        pay = rng.choice(["UPI", "Card", "Wallet", "Cash"], p=[0.46, 0.25, 0.18, 0.11])
        items = [prod["name"][a]]
        for comp, p in COMP.get(items[0], []):
            if rng.random() < p:
                items.append(comp)
        if rng.random() < 0.18:  # random extra item
            items.append(prod["name"][rng.choice(len(prod), p=w)])
        order_promo = rng.random() < (0.30 if new else 0.12) + (0.08 if wk else 0) + (0.08 if fest else 0)
        hour = rng.choice([12, 13, 14, 16, 17, 19, 20, 21, 22], p=[.12, .14, .08, .06, .06, .14, .18, .14, .08])
        ts = d + pd.Timedelta(hours=int(hour), minutes=int(rng.integers(0, 60)))
        for name in dict.fromkeys(items):
            r = prod.iloc[idx[name]]
            price = r["new_price"] if after else r["price"]
            if rng.random() < r["promo"] * (1.6 if order_promo else 0.6):
                dsc = float(rng.choice(base_disc[1:], p=[.15, .25, .25, .2, .15]))
                if rng.random() < 0.035:
                    dsc = float(rng.choice([30, 35, 40]))  # policy breach
            else:
                dsc = 0.0
            q = int(rng.choice([1, 1, 1, 2, 2, 3])) if r["cat"] != "Meals" else int(rng.choice([1, 1, 1, 1, 2]))
            if name in ("Masala Chai", "Mineral Water", "Samosa (2 pc)") and rng.random() < 0.3:
                q += 1
            if dsc >= 15 and r["elas"] < -1 and rng.random() < 0.35:
                q += 1  # elastic items sell more when discounted
            cost = round(r["cost"] * infl * rng.uniform(0.98, 1.02), 2)
            rows.append([f"ORD{oid}", ts, r["ProductID"], name, r["cat"], q, float(price), cost, dsc,
                         "New" if new else "Returning", pay])

df = pd.DataFrame(rows, columns=["OrderID", "OrderDate", "ProductID", "ProductName", "Category", "Quantity", "UnitPrice",
                                 "CostPerUnit", "Discount", "CustomerType", "PaymentMode"])
n = len(df)
df.loc[rng.choice(n, 40, replace=False), "Discount"] = np.nan
bad = rng.choice(n, 90, replace=False)
variants = {"Beverages": ["beverages", "Beverage", "BEVERAGES"], "Snacks": ["snacks", "Snack", "SNACKS "],
            "Meals": ["meals", "Meal", "MEALS"]}
df.loc[bad, "Category"] = [rng.choice(variants[c]) for c in df.loc[bad, "Category"]]
df = df.sort_values("OrderDate").reset_index(drop=True)
df.to_csv("tastybites_orders.csv", index=False)
prod.to_csv("menu_reference.csv", index=False)
print(len(df), df.OrderID.nunique())
