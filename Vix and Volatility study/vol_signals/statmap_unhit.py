"""Unhit StatMap levels from the prior candle / session: does the next one go and get them?

    python "Vix and Volatility study/vol_signals/statmap_unhit.py"

For each pair (target <- prior): the prior candle's 12 StatMap levels (+/- m75, m50, m25, d75, d50, d25 around ITS open)
that the prior candle never reached. Levels reached between the two (e.g. 08:00-09:30 before RTH) are dropped: they
are no longer unhit when the target opens. Then:
  hit_next   the target candle reaches the level
  hit_k3     reached within the target and the next two candles of the same kind
  expected   how often a price at the SAME distance from the target's open is reached, from the target kind's own
             excursion distribution (distance in implied moves; per period) - the chance rate
Grouped by label, by side (with / against the prior candle's direction) and by distance from the target's open.
dev = to 2022, oot = 2023 on. Output: results/statmap_unhit.csv.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY.parent))
sys.path.insert(0, str(STUDY))
from research.scripts.build_15y import load_15y  # noqa: E402
from vol_signals.statmap_study import index_asof, add_vol  # noqa: E402
from vol_signals.statmap_split import make_candles, walk, SIDE  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
PAIRS = [("4H", "4H", "4H <- prior 4H"), ("D", "D", "D <- prior D"), ("W", "W", "W <- prior W"), ("M", "M", "M <- prior M"),
         ("London 02:00-08:00", "Asia 19:00-02:00", "London <- Asia"), ("RTH 09:30-16:00", "London 02:00-08:00", "RTH <- London"),
         ("RTH 09:30-16:00", "Asia 19:00-02:00", "RTH <- Asia"), ("RTH 09:30-16:00", "RTH 09:30-16:00", "RTH <- prior RTH")]
DBUCKET = [0, 0.25, 0.5, 1.0, 1.5, 2.5, 99]
DLAB = ["<0.25", "0.25-0.5", "0.5-1", "1-1.5", "1.5-2.5", ">2.5"]


def period(t):
    return np.where(t.dt.tz_localize(None) <= pd.Timestamp("2022-12-31 23:59"), "dev", "oot")


def survival(x):
    """P(excursion >= u) as a function, from a sample of excursions (implied-move units)."""
    s = np.sort(x[np.isfinite(x)])
    return lambda u: 1 - np.searchsorted(s, u, side="left") / len(s)


def run_pair(tgt, pri, name, H, L):
    t = tgt.sort_values("t0").reset_index(drop=True)
    t["unit"] = t.O * t.vol / 100
    t["per"] = period(t.t0)
    # k-candle forward extremes of the target series (target + next two)
    t["H3"] = t.H[::-1].rolling(3, min_periods=3).max()[::-1]
    t["L3"] = t.L[::-1].rolling(3, min_periods=3).min()[::-1]
    t["up_u"], t["dn_u"] = (t.H - t.O) / t.unit, (t.O - t.L) / t.unit
    t["up3_u"], t["dn3_u"] = (t.H3 - t.O) / t.unit, (t.O - t.L3) / t.unit
    S = {}
    for per in ("dev", "oot"):
        q = t[t.per == per]
        S[per] = {k: survival(q[k].to_numpy()) for k in ("up_u", "dn_u", "up3_u", "dn3_u")}
    p = pri.sort_values("i1").reset_index(drop=True)
    # latest prior candle that ended before the target started
    j = np.searchsorted(p.i1.to_numpy(), t.i0.to_numpy(), side="left") - 1
    rows = []
    for ti, pj in enumerate(j):
        if pj < 0:
            continue
        tr, pr = t.iloc[ti], p.iloc[pj]
        if (tr.t0 - pr.t0) > pd.Timedelta(days=45):
            continue
        g0, g1 = pr.i1 + 1, tr.i0  # minutes between the two candles
        gh = H[g0:g1].max() if g1 > g0 else -np.inf
        gl = L[g0:g1].min() if g1 > g0 else np.inf
        pbull = pr.C > pr.O
        for k in SIDE:
            for sgn in (1, -1):
                X = pr.O + sgn * pr[k]
                if (sgn > 0 and pr.H >= X) or (sgn < 0 and pr.L <= X):
                    continue  # hit in the prior candle
                if (sgn > 0 and gh >= X) or (sgn < 0 and gl <= X):
                    continue  # hit before the target opened
                above = X > tr.O
                dist = abs(X - tr.O) / tr.unit
                hit = tr.H >= X if above else tr.L <= X
                hit3 = (tr.H3 >= X if above else tr.L3 <= X) if np.isfinite(tr.H3) else np.nan
                s = S[tr.per]
                exp1 = s["up_u" if above else "dn_u"](dist)
                exp3 = s["up3_u" if above else "dn3_u"](dist)
                rows.append(dict(pair=name, per=tr.per, label=k, side=("+" if sgn > 0 else "-") + k,
                                 with_prior=("with prior direction" if (sgn > 0) == pbull else "against prior direction"),
                                 above_open=above, dist=dist, hit=hit, exp=exp1, hit3=hit3, exp3=exp3))
    return pd.DataFrame(rows)


def summarise(x):
    x = x.copy()
    x["dbin"] = pd.cut(x.dist, DBUCKET, labels=DLAB, right=False)
    out = []
    for feat in ("ALL", "label", "with_prior", "dbin"):
        groups = [("all", x)] if feat == "ALL" else list(x.groupby(feat, observed=True))
        for val, g in groups:
            r = dict(pair=x.pair.iloc[0], feature=feat, value=str(val))
            for per in ("dev", "oot"):
                q = g[g.per == per]
                q3 = q[q.hit3.notna()]
                r[f"n_{per}"] = len(q)
                r[f"hit_next_{per}"] = q.hit.mean() if len(q) else np.nan
                r[f"expected_{per}"] = q.exp.mean() if len(q) else np.nan
                r[f"hit_3_{per}"] = q3.hit3.astype(float).mean() if len(q3) else np.nan
                r[f"expected_3_{per}"] = q3.exp3.mean() if len(q3) else np.nan
                r[f"median_dist_{per}"] = q.dist.median() if len(q) else np.nan
            out.append(r)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx = index_asof()
    d = load_15y(["nq"]).sort_values("ts").reset_index(drop=True)
    H, L = d.high.to_numpy(), d.low.to_numpy()
    C = {}
    for kind in sorted({k for a, b, _ in PAIRS for k in (a, b)}):
        print(kind, "...")
        C[kind] = walk(add_vol(make_candles(d, kind), "nq", idx))
    rows = []
    for tk, pk, name in PAIRS:
        print(name, "...")
        x = run_pair(C[tk], C[pk], name, H, L)
        rows += summarise(x)
    pd.DataFrame(rows).to_csv(OUT / "statmap_unhit.csv", index=False, float_format="%.4f")
    print("done")


if __name__ == "__main__":
    main()
