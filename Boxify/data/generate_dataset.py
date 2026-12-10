"""Generate boxify_customers.csv: 3 years of subscription data (Dec 2023 - Nov 2026)."""
import numpy as np, pandas as pd
rng = np.random.default_rng(7)
START, END = pd.Timestamp("2023-12-01"), pd.Timestamp("2026-11-30")
N = 12000
CYCLE = {"Monthly": 1, "Quarterly": 3, "Annual": 12}
PRICE = {"Monthly": 999, "Quarterly": 2697, "Annual": 9588}      # per cycle (₹999, ₹899, ₹799 per box)
cities = ["Mumbai", "Delhi", "Bengaluru", "Hyderabad", "Chennai", "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Lucknow", "Kochi", "Indore"]
city_p = np.array([14, 14, 13, 9, 8, 8, 7, 6, 6, 5, 5, 5], float); city_p /= city_p.sum()
city_risk = {"Mumbai": 0, "Delhi": .05, "Bengaluru": -.1, "Hyderabad": 0, "Chennai": -.05, "Pune": -.1, "Kolkata": .15,
             "Ahmedabad": .05, "Jaipur": .35, "Lucknow": .45, "Kochi": .1, "Indore": .4}

# joins grow over time (more sign-ups recently)
days = (END - START).days
t = rng.beta(1.35, 1.0, N)
join = START + pd.to_timedelta((t * (days - 20)).astype(int), unit="D")
age = np.clip(rng.normal(33, 9, N).round(), 18, 65).astype(int)
gender = rng.choice(["Female", "Male", "Other"], N, p=[0.56, 0.41, 0.03])
loc = rng.choice(cities, N, p=city_p)
sub = rng.choice(["Monthly", "Quarterly", "Annual"], N, p=[0.58, 0.27, 0.15])
pay = rng.choice(["Card", "UPI", "PayPal", "Other"], N, p=[0.38, 0.42, 0.12, 0.08])
latent = rng.normal(0, 1, N)                       # hidden engagement propensity
latent += np.where(age >= 35, 0.25, 0) + np.where(sub == "Annual", 0.35, 0) - np.where(age < 25, 0.25, 0)

def base_logit(i):
    a = age[i]
    x = -2.55
    x += 0.55 if a < 25 else (0.2 if a < 35 else (-0.05 if a < 45 else -0.3))
    x += {"Monthly": 0.35, "Quarterly": -0.1, "Annual": -0.55}[sub[i]]
    x += city_risk[loc[i]]
    x += {"Card": -0.2, "UPI": 0.05, "PayPal": 0.1, "Other": 0.35}[pay[i]]
    x += -0.95 * latent[i]
    return x

rows = []
for i in range(N):
    j = join[i]; c = CYCLE[sub[i]]; cycles = 0; cancel = pd.NaT
    bl = base_logit(i)
    while True:
        end_cycle = j + pd.DateOffset(months=c * (cycles + 1))
        if end_cycle > END:
            break
        cycles += 1
        months_in = c * cycles
        x = bl + (0.5 if months_in <= 3 else (0.2 if months_in <= 6 else -0.15))
        if end_cycle >= pd.Timestamp("2025-12-01"):  # churn rising over the past year
            x += 0.35
        p_month = 1 / (1 + np.exp(-x))
        p = 1 - (1 - p_month) ** c                    # cancel chance over a whole cycle
        if rng.random() < p:
            cancel = end_cycle - pd.Timedelta(days=int(rng.integers(0, 3)))
            break
    # boxes received = months covered by paid cycles (+ current paid cycle for active)
    if pd.isna(cancel):
        paid_cycles = cycles + 1
        months_active = int((END.year - j.year) * 12 + END.month - j.month + (1 if END.day >= j.day else 0))
        boxes = max(1, min(months_active, paid_cycles * c))
    else:
        paid_cycles = cycles
        boxes = cycles * c
    disc = rng.choice([1.0, 1.0, 1.0, 0.9, 0.85])     # occasional promo on a cycle
    total = round(paid_cycles * PRICE[sub[i]] * (0.97 + 0.03 * disc), 2)
    eng = int(np.clip(round(55 + 17 * latent[i] + rng.normal(0, 9) - (8 if not pd.isna(cancel) else 0)), 0, 100))
    rows.append([f"BX{100001+i}", j.date(), None if pd.isna(cancel) else cancel.date(), age[i], gender[i], loc[i],
                 sub[i], total, boxes, eng, pay[i]])

df = pd.DataFrame(rows, columns=["CustomerID", "JoinDate", "CancelDate", "Age", "Gender", "Location", "SubscriptionType",
                                 "TotalSpent", "BoxesReceived", "EngagementScore", "PaymentMode"])
# a handful of blanks for the data-cleaning step
df.loc[rng.choice(N, 18, replace=False), "Age"] = np.nan
df.loc[rng.choice(N, 15, replace=False), "Location"] = np.nan
df["Age"] = df["Age"].astype("Int64")
df = df.sort_values("JoinDate").reset_index(drop=True)
df.to_csv("boxify_customers.csv", index=False)
print(len(df), "churned:", df.CancelDate.notna().mean().round(3))
