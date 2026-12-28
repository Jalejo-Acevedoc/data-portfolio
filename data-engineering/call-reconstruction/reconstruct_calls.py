"""Phone systems log one row per ringing extension, not per call. Rebuild real calls from that log."""
import numpy as np, pandas as pd

rng = np.random.default_rng(3)

def synthetic_cdr(n=3000):
    rows = []
    for c in range(n):
        t = pd.Timestamp("2026-03-02 07:00") + pd.Timedelta(days=int(rng.integers(0, 5)),
                                                            seconds=int(rng.integers(0, 32400)))
        caller = f"555{rng.integers(0, 9999):04d}"
        fate = rng.choice(["menu", "answered", "missed"], p=[.18, .64, .18])
        rows.append((c, t, caller, "MENU", 0 if fate != "menu" else int(rng.integers(3, 25)), "ANSWERED"))
        if fate == "menu":
            continue
        rings = int(rng.integers(1, 5))
        for k in range(rings):
            won = fate == "answered" and k == rings - 1
            rows.append((c, t + pd.Timedelta(seconds=8 + 6 * k), caller, f"EXT{rng.integers(101, 109)}",
                         int(rng.gamma(2, 70)) + 5 if won else 0, "ANSWERED" if won else "NO ANSWER"))
    return pd.DataFrame(rows, columns=["call_id", "time", "caller", "destination", "seconds", "disposition"])

cdr = synthetic_cdr()

ext = cdr[cdr.destination != "MENU"]
calls = cdr.groupby("call_id").agg(time=("time", "min"), caller=("caller", "first")).join(
    ext.groupby("call_id").agg(rings=("destination", "size"),
                               answered=("disposition", lambda s: (s == "ANSWERED").any()),
                               talk_seconds=("seconds", "sum")))
calls["outcome"] = np.select([calls.rings.isna(), calls.answered.eq(True)],
                             ["Abandoned in menu", "Answered"], "Not answered")

naive = (ext.disposition == "ANSWERED").mean()
reached = calls[calls.rings.notna()]
print(f"log rows: {len(cdr):,}   real calls: {len(calls):,}\n")
print((calls.outcome.value_counts(normalize=True) * 100).round(1).to_string(), "\n")
print(f"answer rate counting log rows : {naive:.0%}")
print(f"answer rate per real call     : {(reached.outcome == 'Answered').mean():.0%}")
assert len(calls) == cdr.call_id.nunique()
calls.reset_index().to_csv("calls.csv", index=False)
