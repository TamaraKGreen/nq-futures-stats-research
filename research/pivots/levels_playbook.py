"""If this, then that: the same day-trading questions asked of every level, at the 09:30 ET open and after a hit.

    python3 research/pivots/levels_playbook.py

Descriptive only. NQ / ES / GC, days as in conditional.py. Levels: prior day high / low (PDH / PDL, futures day
18:00-17:00), prior week high / low (PWH / PWL, Sunday 18:00 - Friday 17:00; only days with no contract roll since the
prior week began), floor PP / R1 / S1 / R2 / S2 and Camarilla H3 / H4 / L3 / L4 (daily).

    hit        the window trades AT the level: its low <= level <= its high. A session that opens beyond the level and
               stays there has not hit it.
    overnight  18:00-09:30;  RTH 09:30-16:00.
    distance   |09:30 open - level| in prior-day ranges.
    from below / from above    which side of the level the 09:30 open was on (so how the first RTH hit arrives).
    through / back             after the first RTH hit: further in the direction of travel / back where it came from.
                               Moves are measured from the level, on the bars after the hit bar, up to 16:00, in
                               prior-day ranges. The 16:00 close is the last RTH bar's close.

Tables (results/play_*.csv; groups under 20 days are blank):
    likelihood   % hit overnight / RTH / whole day, and RTH % by distance of the open, and for PWH / PWL by whether
                 the level already traded earlier in the week
    again        RTH % given hit / not hit overnight, and by which side RTH opened
    time         half hour of the first RTH hit; % hit later if not hit by 10:00 ... 15:00
    next         what followed the first RTH hit: overall, by arrival side, by time of the hit, by overnight hit
    scale        median prior-day range in points over the last 60 usable days (to turn ranges into points)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.conditional import day_table  # noqa: E402
from research.pivots.core import RESULTS, SYMBOLS, Market, levels_for  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
MIN_N = 20
LEVELS = ["PDH", "PDL", "PWH", "PWL", "PP", "R1", "S1", "R2", "S2", "H3", "H4", "L3", "L4"]
OPP = {"PDH": "PDL", "PDL": "PDH", "PWH": "PWL", "PWL": "PWH", "R1": "S1", "S1": "R1", "R2": "S2", "S2": "R2",
       "H3": "L3", "L3": "H3", "H4": "L4", "L4": "H4"}
DIST = [("0-0.1", 0, .1), ("0.1-0.25", .1, .25), ("0.25-0.5", .25, .5), ("0.5-1", .5, 1), ("1+", 1, 99)]
MOVES = (0.10, 0.25, 0.50)
CUTS = {"10:00": 30, "10:30": 60, "11:00": 90, "12:00": 150, "13:00": 210, "14:00": 270, "15:00": 330}
SLOTS = [("09:30-10:00", 0, 30), ("10:00-12:00", 30, 150), ("12:00-14:00", 150, 270), ("14:00-16:00", 270, 390)]


def build(sym):
    m = Market(sym)
    t = day_table(m)
    L = {"PDH": t.pH, "PDL": t.pL, "PWH": t.pwH.where(t.week_ok), "PWL": t.pwL.where(t.week_ok)}
    for typ in ("floor", "camarilla"):
        names, lv = levels_for(t, typ)
        for k, n in enumerate(names):
            if n in LEVELS:
                L[n] = lv[:, k]
    L = {k: np.asarray(L[k], float) for k in LEVELS}
    wstart = m.week.start.reindex((t.index - pd.to_timedelta(t.index.dayofweek, unit="D")).normalize()).to_numpy()
    rows = []
    for i, (date, d) in enumerate(t.iterrows()):
        s, e, k, r = int(d.start), int(d.end), int(d.rk), int(d.rr)
        h, l, c, el = m.h[k:r], m.l[k:r], m.c[k:r], m.bar_el[k:r] - 930
        n, R, o = r - k, d.pR, d.rthO
        first = {}
        for name in LEVELS:                                      # first RTH bar at each level
            P = L[name][i]
            if np.isfinite(P):
                x = (l <= P) if o >= P else (h >= P)
                j = int(x.argmax())
                first[name] = j if x[j] else -1
        for name, j in first.items():
            P = L[name][i]
            q = dict(symbol=sym, date=date, level=name, dist=abs(o - P) / R, below=o < P,
                     on=bool(d.onL <= P <= d.onH), rth=j >= 0, day=bool(m.l[s:e].min() <= P <= m.h[s:e].max()))
            if name in ("PWH", "PWL"):
                a = wstart[i]
                q["earlier"] = np.nan if not np.isfinite(a) else (
                    float(int(a) < s and m.l[int(a):s].min() <= P <= m.h[int(a):s].max()))
            if j >= 0:
                q["t"] = int(el[j])
                q["close_through"] = float(c[-1] > P if o < P else c[-1] < P)
                q["close_back"] = float(c[-1] < P if o < P else c[-1] > P)
                hh, ll = h[j + 1:], l[j + 1:]
                if len(hh):
                    up, dn = np.maximum.accumulate(hh - P) / R, np.maximum.accumulate(P - ll) / R
                    th, bk = (up, dn) if o < P else (dn, up)
                    q["th_max"], q["bk_max"] = max(th[-1], 0), max(bk[-1], 0)
                    for v in MOVES:
                        a, b = np.searchsorted(th, v - 1e-9), np.searchsorted(bk, v - 1e-9)
                        q[f"th{v}"], q[f"bk{v}"] = float(a < len(hh)), float(b < len(hh))
                        q[f"thf{v}"], q[f"bkf{v}"] = float(a < b), float(b < a)
                op = first.get(OPP.get(name, ""), None)
                if op is not None:                               # hit after this one (its first RTH hit is later)
                    q["opp_later"] = float(op > j)
            rows.append(q)
    return pd.DataFrame(rows), dict(symbol=sym, median_range_60d=float(t.pR.tail(60).median()),
                                    last_day=str(t.index[-1].date()), last_close=float(t.rthC.iloc[-1]))


def pct(x):
    x = x.dropna()
    return x.astype(float).mean() if len(x) >= MIN_N else np.nan


def likelihood(g):
    r = dict(days=len(g), on=pct(g.on), rth=pct(g.rth), day=pct(g.day), dist_med=g.dist.median())
    for n, a, b in DIST:
        q = g[(g.dist >= a) & (g.dist < b)]
        r[f"n {n}"], r[f"rth {n}"] = len(q), pct(q.rth)
    if "earlier" in g and g.earlier.notna().any():
        for v, n in ((1, "earlier"), (0, "fresh")):
            q = g[g.earlier == v]
            r[f"n {n}"], r[f"rth {n}"], r[f"day {n}"] = len(q), pct(q.rth), pct(q.day)
    return r


def again(g):
    r = {}
    for v, n in ((True, "on"), (False, "no_on")):
        q = g[g.on == v]
        r[f"n_{n}"], r[f"rth_{n}"] = len(q), pct(q.rth)
        for b, k in ((True, "open_below"), (False, "open_above")):
            z = q[q.below == b]
            r[f"n_{n}_{k}"], r[f"rth_{n}_{k}"] = len(z), pct(z.rth)
        for dn, a, b in DIST:
            z = q[(q.dist >= a) & (q.dist < b)]
            r[f"n_{n} {dn}"], r[f"rth_{n} {dn}"] = len(z), pct(z.rth)
    return r


def timing(g):
    t = g[g.rth].t
    r = dict(n=len(t), median=np.nan)
    if len(t) >= MIN_N:
        x = int(570 + t.median())
        r["median"] = f"{x // 60:02d}:{x % 60:02d}"
        for q in range(13):
            m = 570 + 30 * q
            r[f"{m // 60:02d}:{m % 60:02d}"] = ((t >= 30 * q) & (t < 30 * q + 30)).mean()
    for k, v in CUTS.items():
        left = g[~(g.t < v)]
        r[f"by {k}"] = (t < v).mean() if len(t) >= MIN_N else np.nan
        r[f"n_left {k}"], r[f"later {k}"] = len(left), pct(left.rth)
    return r


def after(g):
    r = dict(n=len(g))
    if len(g) < MIN_N:
        return r
    for k in ["close_through", "close_back"] + [f"{a}{v}" for a in ("th", "bk", "thf", "bkf") for v in MOVES] + ["opp_later"]:
        r[k] = pct(g[k])
    for k in ("th_max", "bk_max"):
        r[k + "_med"], r[k + "_p75"] = g[k].median(), g[k].quantile(0.75)
    return r


def main():
    P = [build(s) for s in SYMBOLS]
    D = pd.concat([p[0] for p in P], ignore_index=True)
    T = {k: [] for k in ("likelihood", "again", "time", "next")}
    for yr in ("all", "2023+"):
        for (sym, lv), g in (D if yr == "all" else D[D.date >= RECENT]).groupby(["symbol", "level"]):
            k = dict(symbol=sym, level=lv, years=yr)
            T["likelihood"].append(dict(k, **likelihood(g)))
            T["again"].append(dict(k, **again(g)))
            for side, q in (("both", g), ("below", g[g.below]), ("above", g[~g.below])):
                T["time"].append(dict(k, arrives=side, **timing(q)))
                z = q[q.rth]
                conds = [("all", z)] + [(n, z[(z.t >= a) & (z.t < b)]) for n, a, b in SLOTS] + \
                        [("hit overnight", z[z.on]), ("not hit overnight", z[~z.on])]
                T["next"] += [dict(k, arrives=side, when=n, **after(x)) for n, x in conds]
    pd.set_option("display.width", 250)
    out = []
    for n, x in T.items():
        x = pd.DataFrame(x)
        x["o"] = x.level.map(LEVELS.index)
        x = x.sort_values(["years", "symbol", "o"], ascending=[False, True, True], kind="stable").drop(columns="o")
        x.to_csv(RESULTS / f"play_{n}.csv", index=False, float_format="%.4f")
        q = x[(x.years == "all") & (x.symbol == "nq")].drop(columns=["years", "symbol"])
        if n == "next":
            q = q[q.when == "all"]
        out.append(f"=== {n} (NQ, all years)\n" + q.round(3).set_index("level").T.to_string())
    pd.DataFrame([p[1] for p in P]).to_csv(RESULTS / "play_scale.csv", index=False)
    (RESULTS / "play_summary.txt").write_text("\n\n".join(out) + "\n")


if __name__ == "__main__":
    main()
