"""Rebuild the sample dashboards from synthetic data (needs: numpy, playwright + chromium)."""
from pathlib import Path
import numpy as np
from playwright.sync_api import sync_playwright

HERE = Path(__file__).parent
B, O, G, GRID = "#1B75BB", "#E8833A", "#8fa1b3", "#E0E0E0"
MON = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
rng = np.random.default_rng(5)

def short(v, pre="", suf=""):
    a = abs(v)
    s = f"{v/1e6:.1f}M" if a >= 1e6 else f"{v/1e3:.1f}K" if a >= 1e4 else f"{v:,.0f}"
    return pre + s + suf

def T(x, y, s, a="middle", c="#33404d", z=14, w=400):
    return f'<text x="{x:.1f}" y="{y:.1f}" text-anchor="{a}" fill="{c}" font-size="{z}" font-weight="{w}">{s}</text>'
def bar(x, y, w, h, c):
    r = min(4, h, w / 2)
    return f'<path d="M{x:.1f} {y+h:.1f}V{y+r:.1f}q0-{r} {r}-{r}h{w-2*r:.1f}q{r} 0 {r} {r}V{y+h:.1f}z" fill="{c}"/>'
def svg(W, H, s): return f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}">{s}</svg>'

def columns(W, H, labels, series, fmt=short, legend=None):
    top = 44 if legend else 24
    mx = max(max(v) for v, _ in series) * 1.08; band = W / len(labels); n = len(series)
    bw = min(34 if n == 1 else 24, band / n - 6); s = ""; base = H - 28
    for i, l in enumerate(labels):
        x0 = band * (i + .5) - (bw * n + 2 * (n - 1)) / 2
        for j, (v, c) in enumerate(series):
            h = (base - top) * v[i] / mx
            s += bar(x0 + j * (bw + 2), base - h, bw, h, c)
            if n == 1: s += T(band * (i + .5), base - h - 7, fmt(v[i]), z=13)
        s += T(band * (i + .5), H - 8, l, z=13)
    s += f'<path d="M0 {base}H{W}" stroke="{GRID}"/>'
    if legend: s += key(legend)
    return svg(W, H, s)
def key(items):
    s = ""; x = 0
    for l, c in items:
        s += f'<rect x="{x}" y="4" width="13" height="13" rx="3" fill="{c}"/>' + T(x + 20, 15, l, "start", z=14); x += 40 + 8 * len(l)
    return s
def hbars(W, rows, fmt=short, lab=190, c=B):
    s = ""; mx = max(v for _, v in rows); rh = 42
    for i, (l, v) in enumerate(rows):
        w = (W - lab - 80) * v / mx; y = i * rh + 9
        s += T(lab - 12, y + 17, l, "end") + f'<path d="M{lab} {y}h{w-4:.1f}q4 0 4 4v16q0 4-4 4H{lab}z" fill="{c}"/>' + T(lab + w + 8, y + 17, fmt(v), "start")
    return svg(W, rh * len(rows), s)
def lines(W, H, labels, series, lo, hi, fmt, ref=None):
    top, base, L = 40, H - 28, 46; f = lambda v: base - (v - lo) / (hi - lo) * (base - top)
    v0 = series[0][0][0]
    X = [L + 14 + (W - L - 60) * i / (len(labels) - 1) for i in range(len(labels))]; s = ""
    for t in np.linspace(lo, hi, 5): s += f'<path d="M{L} {f(t):.1f}H{W}" stroke="{GRID}"/>' + T(L - 8, f(t) + 5, fmt(t), "end", z=13)
    if ref: s += f'<path d="M{L} {f(ref[0]):.1f}H{W}" stroke="#51606e" stroke-width="1.5" stroke-dasharray="6 4"/>' + (T(L + 6, f(ref[0]) - 8, ref[1], "start", z=13) if v0 < ref[0] else T(W, f(ref[0]) - 8, ref[1], "end", z=13))
    for v, c, _ in series:
        s += f'<path d="M{" L".join(f"{x:.1f} {f(a):.1f}" for x, a in zip(X, v))}" fill="none" stroke="{c}" stroke-width="2.5"/>'
        s += "".join(f'<circle cx="{x:.1f}" cy="{f(a):.1f}" r="5" fill="{c}" stroke="#fff" stroke-width="2"/>' for x, a in zip(X, v))
        s += T(X[-1], f(v[-1]) - 13, fmt(v[-1]), z=14, w=700)
    for x, l in zip(X, labels): s += T(x, H - 6, l, z=13)
    if len(series) > 1: s += key([(n, c) for _, c, n in series])
    return svg(W, H, s)
def table(head, rows, style=lambda i, j, v: ""):
    return "<table><tr>" + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join(
        "<tr>" + "".join(f'<td style="{style(i, j, v)}">{v}</td>' for j, v in enumerate(r)) + "</tr>" for i, r in enumerate(rows)) + "</table>"
def heat(z, rows, cols, W, H):
    L, tp = 92, 26; cw, ch = (W - L) / len(cols), (H - tp) / len(rows); s = ""
    for j, c in enumerate(cols): s += T(L + cw * (j + .5), 16, c, z=13)
    for i, r in enumerate(rows):
        s += T(L - 12, tp + ch * (i + .5) + 5, r, "end")
        for j in range(len(cols)):
            q = z[i][j] / z.max(); rgb = [round(240 + (a - 240) * q) for a in (20, 84, 140)]
            s += f'<rect x="{L+cw*j+1:.1f}" y="{tp+ch*i+1:.1f}" width="{cw-2:.1f}" height="{ch-2:.1f}" rx="3" fill="rgb({rgb[0]},{rgb[1]},{rgb[2]})"/>'
            s += T(L + cw * (j + .5), tp + ch * (i + .5) + 5, int(z[i][j]), c="#fff" if q > .5 else "#22303c", z=13)
    return svg(W, H, s)

def kpi(l, v, d, good=True, vs="vs previous period"):
    return f'<div class="card kpi"><div class="kl">{l}</div><div class="kv">{v}</div><div class="kd"><b style="color:{"#1c7a3e" if good else "#b3322b"}">{d}</b> {vs}</div></div>'
def card(t, body, span): return f'<div class="card" style="grid-column:span {span}"><h2>{t}</h2>{body}</div>'
def page(title, filters, kpis, cards):
    f = "".join(f"<span>{x} <i>▾</i></span>" for x in filters)
    return (f'<header><h1>{title}</h1><div class="f">{f}</div></header><div class="k">{"".join(kpis)}</div>'
            f'<div class="g">{"".join(cards)}</div><footer>Synthetic data. Illustrative sample, not a real company.</footer>')
CSS = """*{box-sizing:border-box;margin:0}body{width:1600px;padding:32px;background:#f3f5f7;font-family:Inter,Arial,sans-serif;color:#1c2733}
header{display:flex;justify-content:space-between;align-items:center;margin-bottom:22px}h1{font-size:34px;color:#1B75BB}
.f{display:flex;gap:10px}.f span{background:#fff;border:1px solid #c3d3e2;border-radius:20px;padding:9px 18px;font-size:15px}.f i{font-style:normal;color:#51606e;margin-left:6px}
.k{display:grid;grid-auto-flow:column;grid-auto-columns:1fr;gap:18px;margin-bottom:18px}.g{display:grid;grid-template-columns:repeat(12,1fr);gap:18px}
.card{background:#fff;border:1px solid #dfe5ea;border-radius:10px;padding:20px 22px;box-shadow:0 1px 3px #0001}.kpi{text-align:center;padding:16px}
.kl{font-size:16px;font-weight:600}.kv{font-size:38px;font-weight:700;margin:6px 0}.kd{font-size:14px;color:#51606e}
h2{font-size:19px;color:#1B75BB;margin-bottom:16px}svg{display:block;font-family:Inter,Arial,sans-serif}table{width:100%;border-collapse:collapse;font-size:15px}
th{background:#1B75BB;color:#fff;text-align:right;padding:10px 12px}td{padding:10px 12px;text-align:right;border-bottom:1px solid #edf0f3;font-variant-numeric:tabular-nums}
th:first-child,td:first-child{text-align:left}footer{margin-top:20px;font-size:14px;color:#51606e}"""

# ---- 1 commercial ------------------------------------------------------------------------
reps = ["Rep A", "Rep B", "Rep C", "Rep D", "Rep E"]
m = 9
target = np.round(np.linspace(410, 470, m)) * 1000
sales = np.round(target * rng.normal(.97, .08, m), -2)
mix = np.array([.27, .23, .20, .17, .13]); perf = np.array([1.09, .98, 1.03, .84, .91])
rt = target.sum() * mix; rs = mix * perf; rs = rs / rs.sum() * sales.sum()
ach = lambda v: f"color:{'#1c7a3e' if v >= 100 else '#b3322b' if v < 90 else '#1c2733'};font-weight:700"
rows = [[r, f"${a:,.0f}", f"${b:,.0f}", f"{b/a:.0%}"] for r, a, b in zip(reps, rt, rs)]
rows.append(["Total", f"${rt.sum():,.0f}", f"${rs.sum():,.0f}", f"{rs.sum()/rt.sum():.0%}"])
inv = 4310
seg = sales.sum() * np.array([.38, .24, .17, .12, .09])
commercial = page("Commercial performance", ["Jan to Sep 2026", "Sales rep", "Customer type"],
    [kpi("Sales", short(sales.sum(), "$"), "▲ 8.4%"), kpi("Target achieved", f"{sales.sum()/target.sum():.0%}", "▲ 3 pts"),
     kpi("Average invoice", f"${sales.sum()/inv:,.0f}", "▲ 2.1%"), kpi("New customers", "126", "▼ 5.3%", False)],
    [card("Sales against target by month", columns(950, 310, MON[:m], [(target, G), (sales, B)], legend=[("Target", G), ("Sales", B)]), 8),
     card("Sales by segment", hbars(440, list(zip(["Services", "Industry", "Retail", "Construction", "Education"], seg)), lambda v: short(v, "$"), 120), 4),
     card("Achievement by sales rep", table(["Sales rep", "Target", "Sales", "Achieved"], rows,
          lambda i, j, v: (ach(int(v[:-1])) if j == 3 else "") + (";font-weight:700" if i == 5 else "")), 6),
     card("Target achieved by month", lines(690, 262, MON[:m], [(sales / target * 100, B, "")], 60, 120, lambda v: f"{v:.0f}%", (100, "Target 100%")), 6)])

# ---- 2 operations ------------------------------------------------------------------------
hrs = [f"{h}:00" for h in range(6, 16)]; days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
prof = np.array([62, 48, 31, 22, 17, 13, 11, 13, 11, 5.]); wk = np.array([.78, 1.1, 1.05, 1.02, .98, .8])
z = np.round(np.outer(wk, prof) * rng.normal(1, .06, (6, 10))); z[5, 6:] = 0; z[0, 8:] = 0
hourly = z.sum(0); daily = z.sum(1); cap = np.array([230, 260, 260, 260, 260, 190.])
wait = [38, 44, 41, 33, 25, 18, 14, 13, 11, 9]; wavg = (hourly * wait).sum() / hourly.sum()
ops = page("Daily operations", ["Average week, Sep 2026", "Site", "Service"],
    [kpi("Visits per week", f"{z.sum():,.0f}", "▲ 4.6%"), kpi("Average wait", f"{wavg:.0f} min", "▼ 3 min"),
     kpi("Arrive before 9:00", f"{hourly[:3].sum()/z.sum():.0%}", "▼ 2 pts"), kpi("Capacity used", f"{z.sum()/cap.sum():.0%}", "▲ 4 pts")],
    [card("Arrivals by weekday and hour", heat(z, days, hrs, 950, 320), 8),
     card("Capacity used by weekday", hbars(440, list(zip(days, daily / cap * 100)), lambda v: f"{v:.0f}%", 60), 4),
     card("Arrivals by hour", columns(690, 280, hrs, [(hourly, B)]), 6),
     card("Average wait by arrival hour (minutes)", lines(690, 280, hrs, [(wait, O, "")], 0, 60, lambda v: f"{v:.0f}", (30, "Service goal 30 min")), 6)])

# ---- 3 satisfaction ----------------------------------------------------------------------
sent, resp = 8420, 1937; pro, pas = 1294, 401; det = resp - pro - pas; nps = (pro - det) / resp * 100
dims = ["Staff", "Service quality", "Process", "Facilities", "Signage"]; sites = ["North", "South", "Mobile"]
sc = np.array([[94, 91, 83, 88, 79], [95, 93, 87, 91, 84], [92, 89, 78, 74, 70]])
trend = [48, 50, 49, 53, 54, 55, 58, 59, 60]  # averages to the period score
def shade(i, j, v):
    if not j: return ""
    q = (sc[i][j - 1] - 68) / 28; c = [round(235 + (a - 235) * q) for a in (27, 117, 187)]
    return f"background:rgb({c[0]},{c[1]},{c[2]});color:{'#fff' if q > .62 else '#1c2733'}"
stack = ""; x = 0
for l, v, c, k in (("Promoters", pro, "#2c7a4b", "#fff"), ("Passives", pas, "#d9a441", "#1c2733"), ("Detractors", det, "#b3322b", "#fff")):
    w = 690 * v / resp; stack += f'<rect x="{x:.1f}" y="0" width="{w-2:.1f}" height="54" rx="4" fill="{c}"/>' + T(x + w / 2, 33, f"{v/resp:.0%}", c=k, z=17, w=700) + T(x + 2, 76, l, "start"); x += w
sat = page("Customer satisfaction", ["Jan to Sep 2026", "Site", "Survey status"],
    [kpi("Surveys sent", f"{sent:,}", "▲ 12.0%"), kpi("Response rate", f"{resp/sent:.1%}", "▲ 1.8 pts"),
     kpi("Net promoter score", f"{nps:.0f}", "▲ 6 pts"), kpi("Comments to review", "214", "▼ 9.1%")],
    [card("Net promoter score by month", lines(690, 300, MON[:m], [(trend, B, "")], 20, 80, lambda v: f"{v:.0f}"), 6),
     card("Who answered", svg(690, 90, stack) + '<div style="height:26px"></div><h2>What detractors mention</h2>' + hbars(690, [("Waiting time", 109), ("Unclear signage", 58), ("Late results", 44)], lab=150), 6),
     card("Positive ratings by site and dimension (%)", table(["Site"] + dims, [[s] + list(r) for s, r in zip(sites, sc)], shade), 12)])

# ---- 4 call centre -----------------------------------------------------------------------
wd = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat"]
tot = np.array([1180, 1090, 1010, 980, 940, 420]); menu = np.round(tot * [.24, .19, .17, .16, .17, .2]); miss = np.round(tot * [.21, .16, .14, .13, .14, .15]); ans = tot - menu - miss
ch = [("7:00", 520), ("8:00", 910), ("9:00", 980), ("10:00", 860), ("11:00", 690), ("12:00", 380), ("13:00", 410), ("14:00", 460), ("15:00", 410)]
assert sum(v for _, v in ch) == tot.sum()
tr = [[d, f"{t:,}", f"{int(a):,}", f"{int(k):,}", f"{int(u):,}", f"{a/(t-u):.0%}"] for d, t, a, k, u in zip(wd, tot, ans, miss, menu)]
tr.append(["Total", f"{tot.sum():,}", f"{int(ans.sum()):,}", f"{int(miss.sum()):,}", f"{int(menu.sum()):,}", f"{ans.sum()/(tot-menu).sum():.0%}"])
calls = page("Call center", ["Sep 2026", "Line", "Business hours"],
    [kpi("Calls received", f"{tot.sum():,}", "▲ 3.2%"), kpi("Answer rate", f"{ans.sum()/(tot-menu).sum():.0%}", "▲ 2 pts", vs="of calls past the menu"),
     kpi("Abandoned in menu", f"{menu.sum()/tot.sum():.0%}", "▼ 1 pt"), kpi("Average call", "3:12", "▲ 0:08", False)],
    [card("Calls by hour", columns(690, 300, [a for a, _ in ch], [([v for _, v in ch], B)]), 6),
     card("Calls lost by weekday", columns(690, 300, wd, [(miss, B), (menu, O)], legend=[("Not answered", B), ("Abandoned in menu", O)]), 6),
     card("Outcome by weekday", table(["Weekday", "Calls", "Answered", "Not answered", "Abandoned in menu", "Answer rate"], tr,
          lambda i, j, v: "font-weight:700" if i == 6 else ""), 12)])

with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1600, "height": 700}, device_scale_factor=1.25)
    for n, h in dict(commercial=commercial, operations=ops, satisfaction=sat, **{"call-center": calls}).items():
        pg.set_content(f'<meta charset="utf-8"><style>{CSS}</style>{h}'); pg.screenshot(path=str(HERE / "images" / f"{n}.png"), full_page=True)
    b.close()
