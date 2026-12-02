"""StatMap: how price moves through the levels inside a candle (run statmap_study.py first for context).

    python "Vix and Volatility study/vol_signals/statmap_paths.py"

Each candle's levels (same walk-forward build as statmap_study.py) form a ladder of 13 prices:
  -d25 -d50 -d75 -m25 -m50 -m75  OPEN  +m75 +m50 +m25 +d75 +d50 +d25   (sorted by price for that candle)
(m = manipulation, d = distribution; 75 / 50 / 25 = the indicator's "75% reach" / median / "25% reach").
Price is walked minute by minute; every time it reaches a new rung of the ladder that is a move. When a minute reaches
rungs both above and below, the order is taken from the minute's own candle (down first if it closed up).
Outputs (results/):
  statmap_transitions.csv  from each level, reached going OUT (extending) or IN (retracing): next level out / in / none
  statmap_hilo.csv         high or low formed first x bullish / bearish
  statmap_extension.csv    furthest level reached above x below the open (joint) and the share bullish in each cell
  statmap_timing.csv       hour (New York) at which the candle's high and low formed
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY.parent))
sys.path.insert(0, str(STUDY))
from research.scripts.build_15y import load_15y  # noqa: E402
from vol_signals.statmap_study import index_asof, candles, add_vol, walk_levels, REG, _first  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
SIDE = ["m75", "m50", "m25", "d75", "d50", "d25"]
NAMES = ["-" + n for n in SIDE[::-1]] + ["OPEN"] + ["+" + n for n in SIDE]
DEPTH = {n: i for i, n in enumerate(["OPEN"] + SIDE)}  # 0 = open ... 6 = d25 (by label, not by price)
EXT_CAT = ["< m75", "m75", "m50", "m25", "d75", "d50", "d25"]


def walk_candle(h, l, o, c, ladder, names):
    """Sequence of rung indices visited, starting at the open (index of 'OPEN' in the sorted ladder)."""
    k = names.index("OPEN")
    seq = [k]
    hb = np.searchsorted(ladder, h, side="right") - 1
    lb = np.searchsorted(ladder, l, side="left")
    for i in range(len(h)):
        up, dn = hb[i] > k, lb[i] < k
        if not up and not dn:
            continue
        order = ("dn", "up") if (up and dn and c[i] >= o[i]) else ("up", "dn")
        for way in order:
            if way == "up" and hb[i] > k:
                for j in range(k + 1, hb[i] + 1):
                    seq.append(j)
                k = hb[i]
            elif way == "dn" and lb[i] < k:
                for j in range(k - 1, lb[i] - 1, -1):
                    seq.append(j)
                k = lb[i]
    return seq


def furthest(o, hi, lo, lv, sign):
    """Furthest label reached on one side (by label depth), from the candle's high or low."""
    best = 0
    for d, n in enumerate(SIDE, start=1):
        x = o + sign * lv[n]
        if (sign > 0 and hi >= x) or (sign < 0 and lo <= x):
            best = max(best, d)
    return best


def run(sym, kind, d, idx):
    a = walk_levels(add_vol(candles(d, kind), sym, idx))
    a = a[a.m50.notna()].reset_index(drop=True)
    H, L, O, C, T = (d[c].to_numpy() for c in ("high", "low", "open", "close", "ts"))
    hours = d.ts.dt.hour.to_numpy()
    trans, rows = [], []
    for r in a.itertuples():
        sl = slice(r.i0, r.i1 + 1)
        h, l, o, c = H[sl], L[sl], O[sl], C[sl]
        lv = {n: getattr(r, n) for n in SIDE}
        prices = [r.O - lv[n] for n in SIDE[::-1]] + [r.O] + [r.O + lv[n] for n in SIDE]
        order = np.argsort(prices, kind="stable")
        ladder = np.array(prices)[order]
        names = [NAMES[i] for i in order]
        oi = names.index("OPEN")
        ch, cl = np.maximum.accumulate(h), np.minimum.accumulate(l)
        for j in range(len(ladder)):
            if j == oi:
                continue
            side = 1 if j > oi else -1
            X = ladder[j]
            t1 = np.searchsorted(ch, X, side="left") if side > 0 else np.searchsorted(-cl, -X, side="left")
            if t1 >= len(h):
                continue
            inner, outer = ladder[j - side], (ladder[j + side] if 0 <= j + side < len(ladder) else np.nan)
            hh, ll = h[t1 + 1:], l[t1 + 1:]
            if side > 0:
                t_in = _first(ll <= inner)
                t_out = _first(hh >= outer) if not np.isnan(outer) else np.inf
                t_open = _first(ll <= r.O)
            else:
                t_in = _first(hh >= inner)
                t_out = _first(ll <= outer) if not np.isnan(outer) else np.inf
                t_open = _first(hh >= r.O)
            nxt = "none" if not np.isfinite(min(t_in, t_out)) else ("out" if t_out < t_in else "in")
            base = abs(X - inner) / abs(outer - inner) if not np.isnan(outer) else np.nan
            trans.append((r.reg, names[j], nxt, base, np.isfinite(t_open), (r.C - X) * side >= 0, (r.C > r.O) == (side > 0)))
        ih, il = int(np.argmax(h)), int(np.argmin(l))
        rows.append(dict(t0=r.t0, reg=r.reg, bull=r.C > r.O, high_first=ih < il,
                         hour_high=hours[r.i0 + ih], hour_low=hours[r.i0 + il],
                         up_max=furthest(r.O, r.H, r.L, lv, +1), dn_max=furthest(r.O, r.H, r.L, lv, -1)))
    return pd.DataFrame(trans, columns=["reg", "level", "next", "chance_out", "back_to_open", "close_beyond", "final_dir_this_side"]), pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx = index_asof()
    T, HL, EX, TM = [], [], [], []
    for sym in ("nq", "es"):
        d = load_15y([sym]).sort_values("ts").reset_index(drop=True)
        for kind in ("RTH", "D", "4H"):
            print(f"{sym} {kind} ...")
            tr, cd = run(sym, kind, d, idx)
            for reg in (0, 1, 2, "all"):
                rn = REG[reg] if reg != "all" else "all"
                t = tr if reg == "all" else tr[tr.reg == reg]
                t = t.assign(lv=t.level.str[1:])
                rowsT = []
                for keys, gg in list(t.groupby("level")) + list(t.groupby("lv")):
                    rowsT.append(dict(level=keys if keys in NAMES else "±" + keys, n=len(gg), out=(gg.next == "out").mean(),
                                      back=(gg.next == "in").mean(), none=(gg.next == "none").mean(),
                                      chance_out=gg.chance_out.mean(), back_to_open=gg.back_to_open.mean(),
                                      close_beyond=gg.close_beyond.mean(), final_dir_this_side=gg.final_dir_this_side.mean()))
                g = pd.DataFrame(rowsT).assign(symbol=sym, candle=kind, regime=rn)
                T.append(g)
                q = cd if reg == "all" else cd[cd.reg == reg]
                hl = pd.crosstab(np.where(q.high_first, "high first", "low first"), np.where(q.bull, "bullish", "bearish"),
                                 normalize=True).stack().rename("share").reset_index()
                hl.columns = ["first", "outcome", "share"]
                HL.append(hl.assign(symbol=sym, candle=kind, regime=rn, n=len(q)))
                ex = q.groupby(["up_max", "dn_max"]).agg(share=("bull", "size"), bull=("bull", "mean")).reset_index()
                ex["share"] = ex["share"] / len(q)
                ex["up_max"] = ex.up_max.map(dict(enumerate(EXT_CAT)))
                ex["dn_max"] = ex.dn_max.map(dict(enumerate(EXT_CAT)))
                EX.append(ex.assign(symbol=sym, candle=kind, regime=rn, n=len(q)))
                if kind in ("RTH", "D"):
                    tm = pd.concat([q.hour_high.value_counts(normalize=True).rename("high"),
                                    q.hour_low.value_counts(normalize=True).rename("low")], axis=1).fillna(0)
                    TM.append(tm.rename_axis("hour").reset_index().assign(symbol=sym, candle=kind, regime=rn))
    pd.concat(T).to_csv(OUT / "statmap_transitions.csv", index=False, float_format="%.4f")
    pd.concat(HL).to_csv(OUT / "statmap_hilo.csv", index=False, float_format="%.4f")
    pd.concat(EX).to_csv(OUT / "statmap_extension.csv", index=False, float_format="%.4f")
    pd.concat(TM).to_csv(OUT / "statmap_timing.csv", index=False, float_format="%.4f")
    print("done")


if __name__ == "__main__":
    main()
