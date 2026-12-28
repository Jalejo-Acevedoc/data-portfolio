"""Match a partner's pre-invoice against our own service log and classify every difference."""
import unicodedata
import numpy as np, pandas as pd

rng = np.random.default_rng(11)

def norm_name(s):
    """'GÓMEZ, Ana' and 'ana gomez' must compare equal."""
    if "," in s:
        last, first = s.split(",", 1)
        s = f"{first} {last}"
    s = unicodedata.normalize("NFD", s)
    return " ".join("".join(c for c in s if unicodedata.category(c) != "Mn").upper().split())

def key(df):
    """Excel turns ids into floats when a cell is blank: '1001.0|77' never matches '1001|77'.
    Casting to int before building the key is what keeps the join from failing silently."""
    return df.patient_id.astype(float).astype(int).astype(str) + "|" + df.service_code.astype(int).astype(str)

# --- synthetic data -------------------------------------------------------------
first, last = ["Ana", "Luis", "Sofía", "Andrés", "María"], ["Gómez", "Pérez", "Muñoz", "Ríos", "Díaz"]
prices = {77: 42000, 81: 58000, 90: 31500, 95: 120000}
n = 800
ours = pd.DataFrame({"patient_id": rng.permutation(np.arange(1000, 1000 + n)),
                     "service_code": rng.choice(list(prices), n)})
ours["name"] = [f"{rng.choice(first)} {rng.choice(last)}" for _ in range(n)]
ours["price"] = ours.service_code.map(prices)

theirs = ours.sample(frac=.97, random_state=1).copy()
theirs["name"] = [f"{x.split()[1].upper()}, {x.split()[0]}" for x in theirs.name]
theirs["patient_id"] = theirs.patient_id.astype(float)
theirs = theirs.reset_index(drop=True)
theirs.loc[:24, "price"] += 1                       # rounding noise
theirs.loc[25:49, "price"] += 6000                  # wrong rate
extra = theirs.iloc[50:62].assign(patient_id=lambda d: d.patient_id + 5000)  # never delivered
theirs = pd.concat([theirs, extra, theirs.iloc[100:109]], ignore_index=True)  # billed twice

# --- reconciliation -------------------------------------------------------------
ours["key"], theirs["key"] = key(ours), key(theirs)
theirs["duplicate"] = theirs.duplicated("key")
m = theirs.merge(ours[["key", "name", "price"]], on="key", how="outer",
                 suffixes=("_billed", "_ours"), indicator=True)
diff = m.price_billed - m.price_ours
same_name = [isinstance(a, str) and isinstance(b, str) and norm_name(a) == norm_name(b)
             for a, b in zip(m.name_billed, m.name_ours)]
m["result"] = np.select(
    [m._merge.eq("right_only"), m._merge.eq("left_only"), m.duplicate.eq(True),
     ~np.array(same_name), diff.abs().between(.01, 1), diff.ne(0)],
    ["Delivered, not billed", "Billed, not in our log", "Billed twice",
     "Name mismatch", "Rounding only", "Wrong rate"], "OK")
at_risk = np.where(m.result.isin(["Billed twice", "Billed, not in our log"]), m.price_billed,
                   np.where(m.result.eq("Wrong rate"), diff, 0))

print(m.result.value_counts().to_string())
print(f"\nrows needing no review: {m.result.isin(['OK', 'Rounding only']).mean():.0%}")
print(f"amount to dispute before paying: {np.nansum(at_risk):,.0f}")
naive = theirs.patient_id.astype(str) + "|" + theirs.service_code.astype(str)
print(f"matches without the id fix: {naive.isin(ours.key).sum()} of {len(theirs)}")
m.drop(columns="_merge").to_csv("reconciliation.csv", index=False)
