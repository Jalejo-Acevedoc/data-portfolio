"""Walk-in clinic: what happens to waiting times if some flexible patients arrive later?

A queue simulation on synthetic arrivals. Every scenario replays the same days and the
same service times, so the only thing that changes is when flexible patients arrive.
"""
import heapq
import numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DAYS, PATIENTS, SERVERS, SERVICE_MIN = 200, 300, 14, 20
OPEN, CLOSE = 6, 16
HOURS = np.arange(OPEN, CLOSE)
ARRIVAL_SHARE = np.array([.27, .21, .14, .10, .08, .06, .05, .05, .03, .01])
FASTING_SHARE = .30          # must come early, never moved
SHIFTS = [0, .10, .20, .30, .40]

def make_day(rng):
    n = rng.poisson(PATIENTS)
    arrive = (rng.choice(HOURS, n, p=ARRIVAL_SHARE) + rng.random(n)) * 60
    return dict(arrive=arrive, flexible=(rng.random(n) > FASTING_SHARE) & (arrive < 9 * 60),
                u=rng.random(n), later=rng.uniform(10.5 * 60, 14.5 * 60, n),
                service=rng.gamma(4, SERVICE_MIN / 4, n))

def simulate(day, share):
    """First come, first served with SERVERS identical staff. Returns arrivals and waits (min)."""
    a = np.where(day["flexible"] & (day["u"] < share), day["later"], day["arrive"])
    order = np.argsort(a); a = a[order]; s = day["service"][order]
    free = [OPEN * 60.0] * SERVERS
    wait = np.empty(len(a))
    for i in range(len(a)):
        begin = max(a[i], heapq.heappop(free))
        wait[i] = begin - a[i]
        heapq.heappush(free, begin + s[i])
    return a, wait

rng = np.random.default_rng(1)
days = [make_day(rng) for _ in range(DAYS)]
means, curves = {}, {}
print("share of flexible     mean wait     90th pct     change in mean wait vs today")
print("early patients moved    (min)         (min)        (95% CI, paired by day)")
for sh in SHIFTS:
    res = [simulate(d, sh) for d in days]
    A, W = (np.concatenate([r[j] for r in res]) for j in (0, 1))
    means[sh] = np.array([r[1].mean() for r in res])
    d = means[sh] - means[0]; ci = 1.96 * d.std(ddof=1) / np.sqrt(DAYS)
    curves[sh] = [W[(A // 60) == h].mean() for h in HOURS]
    txt = "baseline" if sh == 0 else f"{d.mean():+.1f} ± {ci:.1f}"
    print(f"{sh:>12.0%} {W.mean():>18.1f} {np.percentile(W, 90):>13.1f}        {txt}")
moved = np.mean([d["flexible"].mean() for d in days])
print(f"\nflexible early patients are {moved:.0%} of all patients")

plt.rcParams.update({"font.family": "DejaVu Sans", "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(figsize=(8, 5), dpi=150)
for sh, c, lab in ((0, "#8A8A8A", "Today"), (.2, "#E8833A", "20% of flexible patients moved"),
                   (.4, "#1B75BB", "40% of flexible patients moved")):
    ax.plot(HOURS, curves[sh], color=c, lw=2, marker="o", ms=7, mec="white", mew=1.5, label=lab)
ax.set_xticks(HOURS, [f"{h}:00" for h in HOURS]); ax.set_ylim(0)
ax.set(xlabel="Arrival hour", ylabel="Average wait (minutes)")
ax.set_title("Average wait by arrival hour (simulated)", loc="left", fontsize=11, weight="bold")
ax.grid(axis="y", color="#E6E6E6"); ax.set_axisbelow(True); ax.legend(frameon=False)
fig.tight_layout(); fig.savefig("waits.png")
