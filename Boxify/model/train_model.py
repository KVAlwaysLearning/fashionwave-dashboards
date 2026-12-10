"""Train a simple logistic-regression churn model and save scores + metrics for the dashboard.

Target: early churn = cancelled within the first 6 months (the business definition in the brief).
Training set: customers who joined at least 6 months before the data end date, so the outcome is known.
Scored: every customer (used to rank current active customers by risk).
Run:  python Boxify/model/train_model.py   (needs scikit-learn; not needed by the web app)
"""
import json
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, accuracy_score, precision_score, recall_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

HERE = Path(__file__).parent
END = pd.Timestamp("2026-11-30")
d = pd.read_csv(HERE.parent / "data" / "boxify_customers.csv", parse_dates=["JoinDate", "CancelDate"])
d["Location"] = d["Location"].fillna("Unknown")
d["Age"] = d["Age"].fillna(d["Age"].median())
tenure = ((d["CancelDate"].fillna(END) - d["JoinDate"]).dt.days / 30.44)
d["EarlyChurn"] = (d["CancelDate"].notna() & (tenure < 6)).astype(int)

CAT = ["SubscriptionType", "Location", "Gender", "PaymentMode"]
NUM = ["Age", "EngagementScore"]
train_pool = d[d["JoinDate"] <= END - pd.DateOffset(months=6)]
X, y = train_pool[CAT + NUM], train_pool["EarlyChurn"]
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
pipe = Pipeline([
    ("prep", ColumnTransformer([("cat", OneHotEncoder(drop="first", handle_unknown="ignore"), CAT),
                                ("num", StandardScaler(), NUM)])),
    ("lr", LogisticRegression(max_iter=1000)),
])
pipe.fit(Xtr, ytr)
p = pipe.predict_proba(Xte)[:, 1]
pred = (p >= 0.5).astype(int)
tn, fp, fn, tp = confusion_matrix(yte, pred).ravel()
metrics = {
    "target": "Early churn (cancelled within 6 months)",
    "train_rows": int(len(Xtr)), "test_rows": int(len(Xte)),
    "base_rate": float(y.mean()),
    "auc": float(roc_auc_score(yte, p)), "accuracy": float(accuracy_score(yte, pred)),
    "precision": float(precision_score(yte, pred)), "recall": float(recall_score(yte, pred)),
    "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
}
# top-decile lift
order = np.argsort(-p); top = order[: len(p) // 10]
metrics["top10_churn_rate"] = float(np.asarray(yte)[top].mean())

# coefficients as odds ratios (per category vs baseline; per 1 std for numbers)
names = pipe.named_steps["prep"].get_feature_names_out()
coefs = pipe.named_steps["lr"].coef_[0]
co = pd.DataFrame({"Feature": [n.replace("cat__", "").replace("num__", "") for n in names], "Coefficient": coefs})
co["OddsRatio"] = np.exp(co["Coefficient"])
co.sort_values("Coefficient").to_csv(HERE / "coefficients.csv", index=False)

# simple rule for comparison
rule = (train_pool["SubscriptionType"] == "Monthly") & (train_pool["EngagementScore"] < 40)
metrics["rule"] = {"text": "Monthly plan AND engagement score below 40",
                   "share": float(rule.mean()), "early_churn_rate": float(train_pool.loc[rule, "EarlyChurn"].mean()),
                   "others_rate": float(train_pool.loc[~rule, "EarlyChurn"].mean())}

scores = d[["CustomerID"]].copy()
scores["RiskScore"] = pipe.predict_proba(d[CAT + NUM])[:, 1].round(4)
scores.to_csv(HERE / "scores.csv", index=False)
(HERE / "metrics.json").write_text(json.dumps(metrics, indent=2))
print(json.dumps(metrics, indent=2))
print(co.sort_values("Coefficient").round(3).to_string())
