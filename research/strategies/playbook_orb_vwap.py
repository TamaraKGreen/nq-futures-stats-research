"""
"AI Trading Playbook" strategies 02 (5-minute opening range breakout) and 03 (VWAP trend) on NQ, ES and GC.

Rules were fixed before any result was seen; nothing is tuned. Source pages: Zarattini, Barbon & Aziz 2024 (ORB, US
"stocks in play", 2016-2023) and Zarattini & Aziz 2023 (VWAP, QQQ, 2018-01 -> 2023-09).

Hours     NQ / ES 09:30-16:00 ET. GC 08:20-13:30 (COMEX pit hours, this repo's convention); GC 09:30-16:00 = variant.
02 ORB    First 5-minute bar up -> buy stop one tick above its high; down -> sell stop one tick below its low; flat ->
          no trade. Fill at the trigger, or at the bar open if it gapped through. Stop 10% of the 14-day ATR from the
          fill (ATR = mean high-low of the previous 14 full 18:00-17:00 sessions: no roll gaps). One trade a day, out
          at the close. If the entry bar also reaches the stop, 1-minute data can't show the order: counted as
          stopped (base case); variant "opt" counts it as stopped only if the bar also closes beyond the stop.
          Variants: either = first break of either side; rvol1 / rvolhi = first-5-minute volume at least the 14-day
          average / in the top fifth of the previous 252 days (nearest thing to "stocks in play").
03 VWAP   VWAP from the open, (H+L+C)/3 x volume. Long after a 1-minute close above, short after a close below, filled
          at the NEXT bar's open, flat at the close. Variants: signal checked only every 5 / 15 / 30 minutes.
Costs     per side: 1 tick slippage + $2.25 commission and fees, full-size contracts. Shown at 0x, 1x and 2x.
Returns   points / entry price, constant 1x notional; Sharpe = daily mean / sd x sqrt(252), no-trade days count as 0.
Days      needs the opening bar, a bar in the last 2 minutes and 80% of the minutes (drops half days and outages).

Per-day prices are not written out (this repo is public, the market data is not).

Run from the repo root:  python3 research/strategies/playbook_orb_vwap.py
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import pandas as pd
from numba import njit

from research.scripts.build_15y import load_15y

OUT = Path(__file__).resolve().parents[2] / "research" / "output" / "playbook_orb_vwap"
TICK = {"nq": .25, "es": .25, "gc": .10}
PV = {"nq": 20., "es": 50., "gc": 100.}
COMM = 2.25
HOURS = {"nq": (570, 960), "es": (570, 960), "gc": (500, 810), "gc_eq": (570, 960)}
STUDY = {"ORB": ("2016-01-01", "2023-12-31"), "VWAP": ("2018-01-02", "2023-09-28")}


@njit(cache=True)
def orb_day(O, H, L, C, n5, dirn, dist, tick, optimistic):
    """dirn 1 / -1 / 2 (either side). Returns side, entry index, entry, exit, reason (1 stop, 2 close), ambiguous."""
    up, dn = H[:n5].max() + tick, L[:n5].min() - tick
    for k in range(n5, len(O)):
        hu = dirn != -1 and H[k] >= up
        hd = dirn != 1 and L[k] <= dn
        if not (hu or hd):
            continue
        if hu and hd:                                   # both sides in one bar: nearer to the open goes first
            s = 1 if up - O[k] <= O[k] - dn else -1
        else:
            s = 1 if hu else -1
        gap = O[k] >= up if s == 1 else O[k] <= dn
        e = O[k] if gap else (up if s == 1 else dn)
        stop = e - s * dist
        amb = False
        if (L[k] <= stop) if s == 1 else (H[k] >= stop):
            sure = gap or s * (C[k] - stop) <= 0
            amb = not sure
            if sure or not optimistic:
                return s, k, e, stop, 1, amb
        for j in range(k + 1, len(O)):
            if s * (O[j] - stop) <= 0:
                return s, k, e, O[j], 1, amb
            if (L[j] <= stop) if s == 1 else (H[j] >= stop):
                return s, k, e, stop, 1, amb
        return s, k, e, C[-1], 2, amb
    return 0, -1, 0., 0., 0, False


@njit(cache=True)
def vwap_day(O, H, L, C, V, M, step):
    """Returns gross points, sides traded, trades, winning trades (gross), long points, biggest trade."""
    pv = vv = 0.
    pos, entry = 0, 0.
    g = lg = best = 0.
    sides = ntr = win = 0
    n = len(O)
    for k in range(n - 1):
        pv += (H[k] + L[k] + C[k]) / 3 * V[k]
        vv += V[k]
        if vv <= 0 or (M[k] + 1) % step:
            continue
        d = C[k] - pv / vv
        want = 1 if d > 1e-9 else (-1 if d < -1e-9 else pos)            # exact tie (float noise) = keep position
        if want != pos:
            x = O[k + 1]
            if pos:
                p = pos * (x - entry)
                g += p; lg += p if pos == 1 else 0.; win += p > 0; best = max(best, p); sides += 1
            pos, entry = want, x
            sides += 1; ntr += 1
    if pos:
        p = pos * (C[-1] - entry)
        g += p; lg += p if pos == 1 else 0.; win += p > 0; best = max(best, p); sides += 1
    return g, sides, ntr, win, lg, best


def run(key):
    sym = key[:2]
    a, b = HOURS[key]
    df = load_15y(sym)
    w = df.ts.dt.tz_localize(None)
    mod = (w.dt.hour * 60 + w.dt.minute).to_numpy()
    day = df[(mod < 1020) | (mod >= 1080)].groupby("sess").agg(h=("high", "max"), l=("low", "min"), n=("close", "size"))
    day = day[(day.index.dayofweek < 5) & (day.n >= .5 * day.n.median())]
    atr = (day.h - day.l).rolling(14).mean().shift(1)
    m = (mod >= a) & (mod < b)
    d = df[m]
    mm = mod[m] - a
    sess = d.sess.to_numpy()
    cut = np.r_[0, np.flatnonzero(sess[1:] != sess[:-1]) + 1, len(d)]
    O, H, L, C, V = (d[c].to_numpy(float) for c in ("open", "high", "low", "close", "volume"))
    days, n_all = [], 0
    for i, j in zip(cut[:-1], cut[1:]):
        n_all += 1
        t = mm[i:j]
        A = atr.get(pd.Timestamp(sess[i]), np.nan)
        if t[0] == 0 and t[-1] >= b - a - 2 and j - i >= .8 * (b - a) and np.isfinite(A) and (t < 5).sum() >= 3:
            days.append((i, j, A))
    v5 = pd.Series([V[i:i + int((mm[i:j] < 5).sum())].sum() for i, j, _ in days])
    rv = (v5 / v5.rolling(14).mean().shift(1)).to_numpy()
    hi = (pd.Series(rv) >= pd.Series(rv).rolling(252).quantile(.8).shift(1)).to_numpy()
    orb, vw = [], []
    for q, (i, j, A) in enumerate(days):
        o, h, l, c, v, t = O[i:j], H[i:j], L[i:j], C[i:j], V[i:j], mm[i:j]
        s, n5 = pd.Timestamp(sess[i]), int((t < 5).sum())
        dr = int(np.sign(c[n5 - 1] - o[0]))
        base = (0, -1, 0., 0., 0, False)
        r = orb_day(o, h, l, c, n5, dr, .1 * A, TICK[sym], False) if dr else base
        ro = orb_day(o, h, l, c, n5, dr, .1 * A, TICK[sym], True) if dr else base
        re = orb_day(o, h, l, c, n5, 2, .1 * A, TICK[sym], False)
        for name, x, use in (("base", r, True), ("opt", ro, True), ("either", re, True), ("rvol1", r, rv[q] >= 1),
                             ("rvolhi", r, hi[q])):
            x = x if use else base
            orb.append((s, name, x[0], t[x[1]] if x[0] else -1, x[2], x[3], x[4], x[5], .1 * A, o[0]))
        for step in (1, 5, 15, 30):
            vw.append((s, f"{step}min", *vwap_day(o, h, l, c, v, t.astype(np.int64), step), o[0], c[-1]))
    orb = pd.DataFrame(orb, columns="sess variant side min entry exit why amb dist px".split())
    orb["gross"] = orb.side * (orb.exit - orb.entry)
    orb["sides"] = 2 * (orb.side != 0)
    orb["ntr"] = (orb.side != 0).astype(int)
    orb["win"] = (orb.gross > 0).astype(int)
    orb["long_pts"] = orb.gross.where(orb.side == 1, 0)
    vw = pd.DataFrame(vw, columns="sess variant gross sides ntr win long_pts best px close".split())
    return key, orb.assign(strat="ORB", key=key), vw.assign(strat="VWAP", key=key), n_all, len(days)


def stats(d, key, strat, mult):
    sym = key[:2]
    cost = TICK[sym] + COMM / PV[sym]
    net = d.gross - mult * cost * d.sides
    r = (net / d.px).to_numpy()
    sd = r.std(ddof=1)
    eq = np.cumprod(1 + r)
    out = dict(days=len(d), trades=int(d.ntr.sum()), sharpe=r.mean() / sd * 252 ** .5, t=r.mean() / sd * len(r) ** .5,
               ann=100 * (eq[-1] ** (252 / len(r)) - 1), total=100 * (eq[-1] - 1),
               maxdd=100 * (eq / np.maximum.accumulate(np.r_[1, eq])[1:] - 1).min(),
               usd_trade=net.sum() * PV[sym] / max(d.ntr.sum(), 1), win=100 * d.win.sum() / max(d.ntr.sum(), 1),
               breakeven=d.gross.sum() / max(d.sides.sum(), 1) / cost)       # break-even cost, as multiple of 1x
    if strat == "ORB":
        t = d[d.side != 0]
        R = net[t.index] / t.dist
        out["avgR"] = R.mean()
        lev = np.minimum(4, .01 * d.px / d.dist)                             # page sizing: risk 1%, max 4x
        q = r * lev.to_numpy()
        e4 = np.cumprod(1 + q)
        out["sh_sized"] = q.mean() / q.std(ddof=1) * 252 ** .5
        out["ann_sized"] = 100 * (e4[-1] ** (252 / len(q)) - 1)
    return out


def periods(d, strat):
    s0, s1 = STUDY[strat]
    lock = d.sess.iloc[int(.7 * len(d))]
    return {"all": d, "before study": d[d.sess < s0], "study period": d[(d.sess >= s0) & (d.sess <= s1)],
            "after study": d[d.sess > s1], "newest 30%": d[d.sess >= lock]}


if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_rows", 500, "display.max_columns", 50)
    OUT.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(3) as ex:
        res = list(ex.map(run, HOURS))
    rows = []
    for key, orb, vw, n_all, n_ok in res:
        print(f"{key}: {n_ok} of {n_all} days usable, {orb.sess.min().date()} -> {orb.sess.max().date()}")
        for f in (orb, vw):
            strat = f.strat.iloc[0]
            for var, d in f.groupby("variant", sort=False):
                d = d.reset_index(drop=True)
                for p, x in periods(d, strat).items():
                    for mult in (0, 1, 2):
                        x = x.reset_index(drop=True)
                        if len(x) > 50:
                            rows.append(dict(strat=strat, key=key, variant=var, period=p, cost=mult,
                                             **stats(x, key, strat, mult)))
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "summary.csv", index=False, float_format="%.4f")
    b = r[r.variant.isin(["base", "1min"])]
    for strat in ("ORB", "VWAP"):
        x = b[b.strat == strat].dropna(axis=1, how="all").drop(columns=["strat", "variant"])
        print(f"\n===== {strat} base rules\n{x.round(2).to_string(index=False)}")
    print("\n===== variants, all years, 0x / 1x cost")
    print(r[(r.period == "all") & (r.cost < 2)].drop(columns=["period", "t", "total"]).round(2).to_string(index=False))
    print("\n===== variants after the study period, 1x cost")
    print(r[(r.period == "after study") & (r.cost == 1)].pivot_table(index=["strat", "variant"], columns="key", values="sharpe", sort=False).round(2))
    for key, orb, vw, *_ in res:
        o, v = orb[(orb.variant == "base") & (orb.side != 0)], vw[vw.variant == "1min"]
        print(f"\n{key}: ORB entry-bar order unknown {100 * o.amb.mean():.1f}% | stopped {100 * (o.why == 1).mean():.0f}% | "
              f"median stop {o.dist.median():.1f} pts | gross long {o.long_pts.sum():.0f} short {(o.gross - o.long_pts).sum():.0f} pts")
        print(f"    VWAP trades/day {v.ntr.mean():.1f} | gross long {v.long_pts.sum():.0f} short {(v.gross - v.long_pts).sum():.0f} pts")
