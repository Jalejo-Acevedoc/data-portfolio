"""Which appointments are likely to be missed? Synthetic data, time-based validation."""
import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

rng = np.random.default_rng(42)

# --- synthetic appointments: each patient has a hidden tendency to miss ----------
P, N = 2500, 12000
tendency = rng.normal(0, 1.1, P)
df = pd.DataFrame({"patient": rng.integers(0, P, N), "day": np.sort(rng.integers(0, 240, N)),
                   "lead_days": rng.gamma(1.6, 6, N).round(), "hour": rng.integers(7, 17, N),
                   "first_visit": rng.random(N) < .35})
logit = (-3.6 + tendency[df.patient] + .05 * df.lead_days + .35 * df.first_visit
         + .3 * (df.hour >= 15))
df["missed"] = (rng.random(N) < 1 / (1 + np.exp(-logit))).astype(int)

# --- history features: only what was known BEFORE each appointment ----------------
g = df.groupby("patient").missed
df["prior_visits"] = g.cumcount()
df["prior_missed"] = g.cumsum() - df.missed
base = df[df.day < 160].missed.mean()
df["prior_rate"] = (df.prior_missed + 3 * base) / (df.prior_visits + 3)  # shrunk to the average

F = ["lead_days", "hour", "first_visit", "prior_visits", "prior_missed", "prior_rate"]
tr, te = df[df.day < 160], df[df.day >= 160]   # train on the past, test on the future
models = {"Logistic regression": make_pipeline(StandardScaler(), LogisticRegression()),
          "Gradient boosting": HistGradientBoostingClassifier(max_depth=3, learning_rate=.05, random_state=0)}
scores = {"Rule: missed before": te.prior_missed.to_numpy(float)}
for name, m in models.items():
    scores[name] = m.fit(tr[F].astype(float), tr.missed).predict_proba(te[F].astype(float))[:, 1]

y = te.missed.to_numpy()
print(f"train {len(tr):,}  test {len(te):,}  missed in test {y.mean():.1%}\n")
for name, s in scores.items():
    print(f"{name:22s} AUC {roc_auc_score(y, s):.3f}   avg precision {average_precision_score(y, s):.3f}")

def capture(s):
    return np.cumsum(y[np.argsort(-s, kind="stable")]) / y.sum()
s = scores["Logistic regression"]
print("\ncall the riskiest   missed appointments reached   hit rate")
for f in (.05, .10, .20, .30):
    k = int(f * len(y))
    print(f"{f:>12.0%} {capture(s)[k-1]:>24.0%} {y[np.argsort(-s)][:k].mean():>18.0%}")
coef = models["Logistic regression"][-1].coef_[0]
print("\nstandardised coefficients\n" + pd.Series(coef, F).sort_values(ascending=False).round(2).to_string())

plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
x = np.arange(1, len(y) + 1) / len(y) * 100
ax.plot(x, capture(s) * 100, color="#1B75BB", lw=2, label="Logistic regression")
ax.plot([0, 100], [0, 100], color="#777", lw=1.5, ls=(0, (6, 4)), label="Calling at random")
k = int(.2 * len(y)); v = capture(s)[k - 1] * 100
ax.scatter([20], [v], s=70, color="#1B75BB", edgecolor="white", lw=2, zorder=3)
ax.annotate(f"Calling 20% of appointments\nreaches {v:.0f}% of no-shows", (20, v), (30, v - 22), color="#222",
            arrowprops=dict(arrowstyle="-", color="#888"))
ax.set(xlabel="% of appointments called, riskiest first", ylabel="% of no-shows reached", xlim=(0, 100), ylim=(0, 102))
ax.set_title("Where to spend a limited number of reminder calls (synthetic data)", loc="left", fontsize=11, weight="bold")
ax.grid(color="#E6E6E6"); ax.set_axisbelow(True); ax.legend(frameon=False, loc="lower right")
fig.tight_layout(); fig.savefig("gains.png")
