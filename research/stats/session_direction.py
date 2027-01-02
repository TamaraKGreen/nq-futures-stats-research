"""
Does the IB / NY AM / NY RTH close above its open, given where it opened?   (NQ, 2010 -> 2026-12-09)

    python3 research/stats/session_direction.py

Windows (New York): IB 09:30-10:30 | NY AM 08:00-12:00 | RTH 09:30-16:00. Bullish = last close > first open,
bearish = last close < first open (exact ties count as neither).
AM from 09:30 = 09:30-12:00. At 08:00 price is almost always still inside London (4,015 of 4,017 days), so `loc` cannot
split the 08:00 window; this one asks the same question from the cash open.
Conditions, all known at the window's own open (08:00 for NY AM, 09:30 for the others):
  pd_gp / pw_gp  open above / inside / below the previous day's / week's golden pocket = low + 0.5 to 0.618 x range
                 (day 18:00-17:00, week Sun 18:00 - Fri 17:00; same definition as the Session & HTF Key Levels indicator)
  rel            London (02:00-08:00) vs Asia (19:00-02:00), as in the ALN profiler:
                   London engulfs Asia   took the Asia high and low      Asia engulfs London  took neither
                   London partial up     took the high only              London partial down  took the low only
  loc            above both highs | above London, inside Asia | inside London | below London, inside Asia | below both lows
Excluded: contract rolls, holidays / early closes, and the day / week after them when it uses their levels (pivots/core.py).

Each cell: n, % bullish, % bearish, Wilson 95% range, difference from all other days in the same table (pts), p (Fisher),
q (Benjamini-Hochberg over every cell of the table family), and % bullish in dev / holdout / oot.
"""
import sys
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from scipy.stats import fisher_exact
from research.pivots.core import Market

OUT = ROOT / "research" / "output" / "session_direction"
WINDOWS = {"IB": (570, 630), "NY AM": (480, 720), "RTH": (570, 960), "AM from 09:30": (570, 720)}
DEV_END, HOLD_END = pd.Timestamp("2022-12-31"), pd.Timestamp("2025-07-09")
ORDER = {
    "pd_gp": ["above", "inside", "below"], "pw_gp": ["above", "inside", "below"],
    "rel": ["London engulfs Asia", "Asia engulfs London", "London partial up", "London partial down"],
    "loc": ["above both highs", "above London, inside Asia", "inside London", "below London, inside Asia", "below both lows"],
}
CONDS = list(ORDER)
MIN_COMBO = 50
MIN_CELL = 20


def pocket(o, h, l):
    lo, hi = l + 0.5 * (h - l), l + 0.618 * (h - l)
    return "above" if o > hi else "below" if o < lo else "inside"


def table(sym="nq"):
    m = Market(sym)
    day, week = m.day.copy(), m.week.copy()
    for t in (day, week):
        t["pH"], t["pL"] = t.H.shift(1), t.L.shift(1)
    rows = []
    for d, r in day.iterrows():
        if r.n < 1000 or d in m.rolls:
            continue
        s = slice(int(r.start), int(r.end))
        mi, o, h, l, c = m.mins[s], m.o[s], m.h[s], m.l[s], m.c[s]
        asia, lon = (mi >= 1140) | (mi < 120), (mi >= 120) & (mi < 480)
        rth = (mi >= 570) & (mi < 960)
        if asia.sum() < 168 or lon.sum() < 144 or rth.sum() < 370:        # 40% coverage as in session_profiles; full RTH
            continue
        ah, al, lh, ll = h[asia].max(), l[asia].min(), h[lon].max(), l[lon].min()
        up, dn = lh > ah, ll < al
        rel = ORDER["rel"][0 if up and dn else 1 if not up and not dn else 2 if up else 3]
        wk = d - pd.Timedelta(days=d.dayofweek)
        w = week.loc[wk] if wk in week.index and week.loc[wk].ok else None
        for name, (a, b) in WINDOWS.items():
            k = np.flatnonzero((mi >= a) & (mi < b))
            if mi[k[0]] > a + 2 or mi[k[-1]] < b - 3:
                continue
            op, cl = o[k[0]], c[k[-1]]
            loc = ("above both highs" if op > max(ah, lh) else "below both lows" if op < min(al, ll) else
                   "inside London" if ll <= op <= lh else
                   "above London, inside Asia" if op > lh else "below London, inside Asia")
            rows.append(dict(date=d, window=name, open=op, close=cl, ret=(cl / op - 1) * 100, bull=cl > op, bear=cl < op,
                             pd_gp=pocket(op, r.pH, r.pL) if r.ok else None,
                             pw_gp=pocket(op, w.pH, w.pL) if w is not None else None, rel=rel, loc=loc))
    t = pd.DataFrame(rows)
    t["period"] = np.where(t.date <= DEV_END, "dev", np.where(t.date <= HOLD_END, "holdout", "oot"))
    return t


def wilson(k, n, z=1.96):
    p = k / n; c = p + z * z / (2 * n); s = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)); q = 1 + z * z / n
    return (c - s) / q * 100, (c + s) / q * 100


def cells(t, keys, min_n=MIN_CELL):
    """One row per window x value of the keys; the comparison group is every other day that has all the keys."""
    out = []
    for w, g in t.dropna(subset=keys).groupby("window"):
        K, N = g.bull.sum(), len(g)
        for v, x in g.groupby(keys):
            n, k = len(x), int(x.bull.sum())
            if n < min_n or N - n < MIN_CELL:
                continue
            lo, hi = wilson(k, n)
            row = {"window": w, "condition": " x ".join(keys), "value": " | ".join(v), "n": n, "bull": k / n * 100,
                   "bear": x.bear.mean() * 100, "ci_lo": lo, "ci_hi": hi, "rest": (K - k) / (N - n) * 100}
            row["diff"] = row["bull"] - row["rest"]
            row["med_ret"] = x.ret.median()
            row["p"] = fisher_exact([[k, n - k], [K - k, N - n - K + k]])[1]
            for p in ("dev", "holdout", "oot"):
                y = x[x.period == p]
                b = g[g.period == p].bull.mean() * 100
                row[f"{p}_n"], row[f"{p}_bull"], row[f"{p}_base"] = len(y), y.bull.mean() * 100 if len(y) else np.nan, b
            out.append(row)
    return pd.DataFrame(out)


def bh(p):
    p = np.asarray(p); n = len(p); i = np.argsort(p)
    q = np.minimum.accumulate((p[i] * n / np.arange(1, n + 1))[::-1])[::-1]
    r = np.empty(n); r[i] = np.minimum(q, 1)
    return r


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 260, "display.max_rows", 500, "display.max_columns", 40, "display.max_colwidth", 90)
    t = table()
    t.to_csv(OUT / "days.csv.gz", index=False)
    print("days", t.date.nunique(), t.date.min().date(), t.date.max().date())
    b = t.groupby("window").agg(n=("bull", "size"), bull=("bull", "mean"), bear=("bear", "mean"), med_ret=("ret", "median"))
    b[["bull", "bear"]] *= 100
    print(b.round(2).to_string())
    print((t.pivot_table(index="window", columns="period", values="bull", aggfunc="mean") * 100).round(1).to_string())
    single = pd.concat([cells(t, [k]) for k in CONDS], ignore_index=True)
    combo = pd.concat([cells(t, list(k), MIN_COMBO) for r in (2, 3, 4) for k in combinations(CONDS, r)], ignore_index=True)
    for name, x in (("single", single), ("combo", combo)):
        x["q"] = bh(x.p)
        x.round(4).to_csv(OUT / f"{name}.csv", index=False)
    cols = ["window", "condition", "value", "n", "bull", "bear", "ci_lo", "ci_hi", "rest", "diff", "med_ret", "p", "q",
            "dev_bull", "holdout_bull", "oot_bull", "oot_n"]
    for w in WINDOWS:
        print(f"\n== {w}"); x = single[single.window == w].copy()
        x["o"] = [CONDS.index(a) * 10 + ORDER[a].index(v) for a, v in zip(x.condition, x.value)]
        print(x.sort_values("o")[cols[1:]].round(3).to_string(index=False))
    print(f"\ncombos tested {len(combo)}; p<0.05: {(combo.p < .05).sum()} (chance ~{len(combo) * .05:.0f}); q<0.10: {(combo.q < .1).sum()}")
    print(combo.sort_values("p").head(25)[cols].round(3).to_string(index=False))
    return t


if __name__ == "__main__":
    main()
