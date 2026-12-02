"""StatMap statistics split by candle timeframe and by session (NQ).

    python "Vix and Volatility study/vol_signals/statmap_split.py"

Candles: 1H, 4H (also per 4-hour block), D (futures day 18:00-17:00), W (futures week), M (futures month).
Sessions (New York time, as in the Session StatMap): RTH 09:30-16:00, NY futures 08:00-17:00, London 02:00-08:00,
Asia 19:00-02:00, Midnight-5pm 00:00-17:00.
Levels are rebuilt walk-forward as the indicators do (implied-move units, last 250 candles of the same kind in the same
VIX/VIX3M regime, 30 minimum). For each kind x regime: calibration, first manip-median side vs final direction,
next-level odds vs chance, return-to-open and final direction by deepest level, high/low order x outcome, session
shapes and when (in the candle) the high and low formed. Output: results/statmap_split.csv (long format).
"""
import sys
from collections import deque
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY.parent))
sys.path.insert(0, str(STUDY))
from research.scripts.build_15y import load_15y  # noqa: E402
from vol_signals.statmap_study import index_asof, add_vol, REG, _first  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
SIDE = ["m75", "m50", "m25", "d75", "d50", "d25"]
SESS = {"RTH 09:30-16:00": (570, 960), "NY futures 08:00-17:00": (480, 1020), "London 02:00-08:00": (120, 480),
        "Asia 19:00-02:00": (1140, 120), "Midnight-5pm 00:00-17:00": (0, 1020)}


def make_candles(d, kind):
    mins = (d.ts.dt.hour * 60 + d.ts.dt.minute).to_numpy()
    sess = d.sess
    minbars = 20
    if kind == "1H":
        key = sess.astype(str) + "_" + d.ts.dt.hour.astype(str).str.zfill(2)
        minbars = 40
    elif kind == "4H":
        key = sess.astype(str) + "_" + (((mins - 1080) % 1440) // 240).astype(str)
        minbars = 120
    elif kind == "D":
        key = sess.astype(str)
        minbars = 600
    elif kind == "W":
        key = sess.dt.to_period("W-FRI").astype(str)
        minbars = 2000
    elif kind == "M":
        key = sess.dt.to_period("M").astype(str)
        minbars = 8000
    else:
        a, b = SESS[kind]
        m = (mins >= a) & (mins < b) if b > a else (mins >= a) | (mins < b)
        key = sess.astype(str).where(m)
        minbars = int(0.8 * (((b - a) % 1440) or 1440))
    g = d.assign(key=key).dropna(subset=["key"]).reset_index()
    c = g.groupby("key", sort=False).agg(t0=("ts", "first"), i0=("index", "first"), i1=("index", "last"),
                                         O=("open", "first"), H=("high", "max"), L=("low", "min"), C=("close", "last"),
                                         n=("open", "size"))
    c = c[c.n >= minbars].sort_values("t0").reset_index(drop=True)
    c["block"] = c.t0.dt.hour
    return c


def walk(a, lookback=250, min_n=30, raw_n=60):
    mu, du, rg = a.mu.to_numpy(), a.du.to_numpy(), a.reg.to_numpy()
    per = {r: deque(maxlen=lookback) for r in (-1, 0, 1, 2)}
    allq = deque(maxlen=lookback)
    cnt = {r: 0 for r in (-1, 0, 1, 2)}
    lv = np.full((len(a), 6), np.nan)
    manip, dist = a.manip.to_numpy(), a.dist.to_numpy()
    raw = np.full((len(a), 2), np.nan)
    for i in range(len(a)):
        r = rg[i]
        src = per[r] if (r >= 0 and cnt[r] >= min_n) else allq
        if i >= 60 and len(src) >= min_n:
            m = np.array([mu[j] for j in src])
            dd = np.array([du[j] for j in src])
            lv[i, :3] = np.percentile(m, [25, 50, 75])
            lv[i, 3:] = np.percentile(dd, [25, 50, 75])
            raw[i] = [np.median(manip[max(0, i - raw_n):i]), np.median(dist[max(0, i - raw_n):i])]
        per[r].append(i)
        cnt[r] += 1
        allq.append(i)
    f = (a.O * a.vol / 100).to_numpy()[:, None]
    lv = lv * f
    for k, n in enumerate(SIDE):
        a[n] = lv[:, k]
    a["raw_m50"], a["raw_d50"] = raw[:, 0], raw[:, 1]
    return a[a.m50.notna()].reset_index(drop=True)


def analyse(a, d):
    H, L = d.high.to_numpy(), d.low.to_numpy()
    cand, lvl = [], []
    for r in a.itertuples():
        h, l, O = H[r.i0:r.i1 + 1], L[r.i0:r.i1 + 1], r.O
        lv = {n: getattr(r, n) for n in SIDE}
        n = len(h)
        ih, il = int(np.argmax(h)), int(np.argmin(l))
        eu, ed = _first(h >= O + lv["m50"]), _first(l <= O - lv["m50"])

        def deepest(sign):
            best = 0
            for k, nm in enumerate(SIDE, start=1):
                if (sign > 0 and r.H >= O + lv[nm]) or (sign < 0 and r.L <= O - lv[nm]):
                    best = k
            return best
        cand.append(dict(reg=r.reg, block=r.block, bull=r.C > r.O, high_first=ih < il, pos_high=ih / n, pos_low=il / n,
                         cal_m50=r.manip >= lv["m50"], cal_d50=r.dist >= lv["d50"], raw_m50=r.manip >= r.raw_m50,
                         raw_d50=r.dist >= r.raw_d50, first_m50=(np.nan if not np.isfinite(min(eu, ed)) or eu == ed else float(eu < ed)),
                         up_max=deepest(1), dn_max=deepest(-1)))
        prices = [O - lv[k] for k in SIDE[::-1]] + [O] + [O + lv[k] for k in SIDE]
        names = ["-" + k for k in SIDE[::-1]] + ["OPEN"] + ["+" + k for k in SIDE]
        order = np.argsort(prices, kind="stable")
        ladder = np.array(prices)[order]
        names = [names[i] for i in order]
        oi = names.index("OPEN")
        ch, cl = np.maximum.accumulate(h), np.minimum.accumulate(l)
        for j in range(len(ladder)):
            if j == oi:
                continue
            side = 1 if j > oi else -1
            X = ladder[j]
            t1 = np.searchsorted(ch, X) if side > 0 else np.searchsorted(-cl, -X)
            if t1 >= n:
                continue
            inner = ladder[j - side]
            outer = ladder[j + side] if 0 <= j + side < len(ladder) else np.nan
            hh, ll = h[t1 + 1:], l[t1 + 1:]
            if side > 0:
                t_in, t_out, t_open = _first(ll <= inner), (_first(hh >= outer) if outer == outer else np.inf), _first(ll <= O)
            else:
                t_in, t_out, t_open = _first(hh >= inner), (_first(ll <= outer) if outer == outer else np.inf), _first(hh >= O)
            nxt = "none" if not np.isfinite(min(t_in, t_out)) else ("out" if t_out < t_in else "in")
            lvl.append(dict(reg=r.reg, block=r.block, level=names[j][1:], next=nxt,
                            chance=abs(X - inner) / abs(outer - inner) if outer == outer else np.nan,
                            back_open=np.isfinite(t_open), final_side=(r.C > O) == (side > 0)))
    return pd.DataFrame(cand), pd.DataFrame(lvl)


def summarise(c, lv, kind, sub):
    rows = []
    for reg in (0, 1, 2, "all"):
        q = c if reg == "all" else c[c.reg == reg]
        z = lv if reg == "all" else lv[lv.reg == reg]
        if len(q) < 25:
            continue
        rn = REG[reg] if reg != "all" else "all"
        base = dict(kind=kind, sub=sub, regime=rn)

        def put(metric, value, n=len(q)):
            rows.append({**base, "metric": metric, "value": value, "n": n})
        put("candles", len(q))
        put("calibration: manip median reached (target 50%)", q.cal_m50.mean())
        put("calibration: dist median reached (target 50%)", q.cal_d50.mean())
        put("original StatMap: manip median reached", q.raw_m50.mean())
        put("original StatMap: dist median reached", q.raw_d50.mean())
        f = q.first_m50.dropna()
        put("first manip-median side = final direction", ((f == 1) == q.loc[f.index, "bull"]).mean(), len(f))
        put("bullish", q.bull.mean())
        for hf in (True, False):
            for b in (True, False):
                put(f"{'high' if hf else 'low'} first & {'bullish' if b else 'bearish'}", ((q.high_first == hf) & (q.bull == b)).mean())
        one = ((q.up_max >= 4) & (q.dn_max <= 2)) | ((q.dn_max >= 4) & (q.up_max <= 2))
        put("shape: one-sided (one side >= dist 75%, other inside manip median)", one.mean())
        put("shape: range (both sides inside manip 25%)", ((q.up_max <= 3) & (q.dn_max <= 3)).mean())
        put("shape: two-sided wide (both sides >= dist 75%)", ((q.up_max >= 4) & (q.dn_max >= 4)).mean())
        for lo, hi, nm in ((0, 0.1, "first 10%"), (0.1, 0.5, "10-50%"), (0.5, 0.9, "50-90%"), (0.9, 1.01, "last 10%")):
            put(f"high formed in {nm} of the candle", ((q.pos_high >= lo) & (q.pos_high < hi)).mean())
            put(f"low formed in {nm} of the candle", ((q.pos_low >= lo) & (q.pos_low < hi)).mean())
        for name in SIDE:
            g = z[z.level == name]
            if len(g) < 20:
                continue
            put(f"{name}: next level OUT", (g.next == "out").mean(), len(g))
            put(f"{name}: next level OUT (chance)", g.chance.mean(), len(g))
            put(f"{name}: back to the open after touching", g.back_open.mean(), len(g))
            put(f"{name}: candle finishes on this side", g.final_side.mean(), len(g))
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx = index_asof()
    d = load_15y(["nq"]).sort_values("ts").reset_index(drop=True)
    rows = []
    for kind in ["1H", "4H", "D", "W", "M"] + list(SESS):
        print(kind, "...")
        a = walk(add_vol(make_candles(d, kind), "nq", idx))
        c, lv = analyse(a, d)
        rows += summarise(c, lv, kind, "all")
        if kind in ("1H", "4H"):
            for b in sorted(c.block.unique()):
                rows += summarise(c[c.block == b], lv[lv.block == b], kind, f"{b:02d}:00")
    res = pd.DataFrame(rows)
    res.to_csv(OUT / "statmap_split.csv", index=False, float_format="%.4f")
    print(len(res), "rows")


if __name__ == "__main__":
    main()
