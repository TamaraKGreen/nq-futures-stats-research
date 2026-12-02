"""StatMap for a systematic trader: probabilities from KNOWN information only (NQ).

    python "Vix and Volatility study/vol_signals/statmap_conditional.py"

A) Before the candle opens - condition on the prior candle / session (finished, so known) and on where the new candle
   opens against the prior candle's range:
     4H <- prior 4H, D <- prior D, W <- prior W, M <- prior M,
     London <- Asia, RTH <- London, RTH <- Asia, RTH <- prior RTH.
   Prior features: direction, shape, close location vs its own levels, first manip-median side.
   Target outcomes: bullish, first manip-median side up, reaches + / - dist median, two-sided (both manip medians),
   high formed first.
B) While the candle runs - at 25 / 50 / 75 % of the candle's minutes, the state is the deepest level reached so far
   above and below the open and which side of the open price is on. Outcomes: finishes bullish, finishes beyond the
   + / - manip median, reaches the + / - dist median by the end.
Every probability is reported for dev (to 2022) and oot (2023 on) separately, with counts; a condition is only useful
if both agree. Output: results/statmap_seq.csv, results/statmap_live.csv, results/statmap_candles_cond.parquet.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY.parent))
sys.path.insert(0, str(STUDY))
from research.scripts.build_15y import load_15y  # noqa: E402
from vol_signals.statmap_study import index_asof, add_vol, _first  # noqa: E402
from vol_signals.statmap_split import make_candles, walk, SIDE  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
KINDS = ["4H", "D", "W", "M", "Asia 19:00-02:00", "London 02:00-08:00", "RTH 09:30-16:00"]
SHORT = {"Asia 19:00-02:00": "Asia", "London 02:00-08:00": "London", "RTH 09:30-16:00": "RTH"}
DEPTH = ["none", "m75", "m50", "m25", "d75", "d50", "d25"]
CHECK = (0.25, 0.5, 0.75)


def depth_from(ext, lv):
    """Deepest label reached for an excursion `ext` (points from the open)."""
    d = 0
    for k, n in enumerate(SIDE, start=1):
        if ext >= lv[n]:
            d = k
    return d


def features(a, d, ts):
    H, L, Cl = d.high.to_numpy(), d.low.to_numpy(), d.close.to_numpy()
    rows, live = [], []
    for r in a.itertuples():
        h, l, c = H[r.i0:r.i1 + 1], L[r.i0:r.i1 + 1], Cl[r.i0:r.i1 + 1]
        O, n = r.O, len(h)
        lv = {k: getattr(r, k) for k in SIDE}
        up, dn = depth_from(r.H - O, lv), depth_from(O - r.L, lv)
        eu, ed = _first(h >= O + lv["m50"]), _first(l <= O - lv["m50"])
        first = "none" if not np.isfinite(min(eu, ed)) or eu == ed else ("up" if eu < ed else "down")
        mv = r.C - O
        if mv >= lv["d50"]:
            cz = "close >= +dist median"
        elif mv >= lv["m50"]:
            cz = "close +manip med..+dist med"
        elif mv > -lv["m50"]:
            cz = "close inside manip medians"
        elif mv > -lv["d50"]:
            cz = "close -manip med..-dist med"
        else:
            cz = "close <= -dist median"
        if up >= 4 and dn <= 2:
            shape = "one-sided up"
        elif dn >= 4 and up <= 2:
            shape = "one-sided down"
        elif up <= 3 and dn <= 3:
            shape = "range"
        elif up >= 4 and dn >= 4:
            shape = "two-sided wide"
        else:
            shape = "other"
        rows.append(dict(t0=r.t0, t1=ts[r.i1], reg=r.reg, O=O, H=r.H, L=r.L, C=r.C, bull=r.C > O, up=up, dn=dn,
                         first=first, cz=cz, shape=shape, high_first=int(np.argmax(h)) < int(np.argmin(l)),
                         m50=lv["m50"], d50=lv["d50"]))
        ch, cl = np.maximum.accumulate(h), np.minimum.accumulate(l)
        for f in CHECK:
            i = max(0, int(n * f) - 1)
            su, sd = depth_from(ch[i] - O, lv), depth_from(O - cl[i], lv)
            live.append(dict(t0=r.t0, reg=r.reg, check=f, su=min(su, 5), sd=min(sd, 5), side="above open" if c[i] >= O else "below open",
                             bull=r.C > O, beyond_up=mv >= lv["m50"], beyond_dn=mv <= -lv["m50"], reach_up=up >= 5, reach_dn=dn >= 5,
                             fwd=(r.C - c[i]) / lv["d50"], fwd_up=r.C > c[i],
                             mfe=(h[i + 1:].max() - c[i]) / lv["d50"] if i + 1 < n else 0.0,
                             mae=(c[i] - l[i + 1:].min()) / lv["d50"] if i + 1 < n else 0.0))
    return pd.DataFrame(rows), pd.DataFrame(live)


def period(t):
    return np.where(t.dt.tz_localize(None) <= pd.Timestamp("2022-12-31 23:59"), "dev", "oot")


OUTC = {"bullish": lambda q: q.bull, "first manip median UP": lambda q: (q["first"] == "up")[q["first"] != "none"],
        "reaches +dist median": lambda q: q.up >= 5, "reaches -dist median": lambda q: q.dn >= 5,
        "two-sided (both manip medians)": lambda q: (q.up >= 2) & (q.dn >= 2), "high formed first": lambda q: q.high_first}


def seq_table(tgt, pri, name):
    """Join each target candle to the latest prior candle that finished before it opened."""
    t = tgt.sort_values("t0").copy()
    p = pri.sort_values("t1").rename(columns=lambda c: "p_" + c)
    j = pd.merge_asof(t, p, left_on="t0", right_on="p_t1", direction="backward", allow_exact_matches=False)
    j = j[(j.t0 - j.p_t1) < pd.Timedelta(days=40)].copy()
    rng = (j.p_H - j.p_L).replace(0, np.nan)
    pos = (j.O - j.p_L) / rng
    j["open_vs_prior"] = np.select([j.O > j.p_H, pos >= 0.5, j.O >= j.p_L], ["open above prior high", "open upper half of prior", "open lower half of prior"], "open below prior low")
    j["prior_dir"] = np.where(j.p_bull, "prior bullish", "prior bearish")
    j["prior_first"] = "prior first manip: " + j.p_first
    j["period"] = period(j.t0)
    rows = []
    for feat in ("prior_dir", "p_shape", "p_cz", "prior_first", "open_vs_prior"):
        for val, g in [("ALL (base rate)", j)] + list(j.groupby(feat)):
            r = dict(pair=name, feature=feat, value=val)
            for per in ("dev", "oot"):
                q = g[g.period == per]
                r[f"n_{per}"] = len(q)
                for on, fn in OUTC.items():
                    x = fn(q)
                    r[f"{on} | {per}"] = x.mean() if len(x) else np.nan
            rows.append(r)
    return rows


def live_table(lv, kind):
    lv = lv.copy()
    lv["period"] = period(lv.t0)
    rows = []
    for (chk, su, sd, side), g in lv.groupby(["check", "su", "sd", "side"]):
        r = dict(kind=kind, check=chk, up_so_far=DEPTH[su] if su < 5 else "d50+", down_so_far=DEPTH[sd] if sd < 5 else "d50+", side=side)
        for per in ("dev", "oot"):
            q = g[g.period == per]
            r[f"n_{per}"] = len(q)
            for on, col in (("finishes bullish", "bull"), ("closes beyond +manip med", "beyond_up"), ("closes beyond -manip med", "beyond_dn"),
                            ("reaches +dist median", "reach_up"), ("reaches -dist median", "reach_dn"),
                            ("close above checkpoint price", "fwd_up"), ("avg move to close (x dist median)", "fwd"),
                            ("avg further rise (x dist median)", "mfe"), ("avg further fall (x dist median)", "mae")):
                r[f"{on} | {per}"] = q[col].mean() if len(q) else np.nan
        rows.append(r)
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx = index_asof()
    d = load_15y(["nq"]).sort_values("ts").reset_index(drop=True)
    ts = d.ts
    C, LIVE = {}, []
    for kind in KINDS:
        print(kind, "...")
        a = walk(add_vol(make_candles(d, kind), "nq", idx))
        c, lv = features(a, d, ts)
        C[kind] = c
        LIVE += live_table(lv, SHORT.get(kind, kind))
    pairs = [("4H", "4H", "4H <- prior 4H"), ("D", "D", "D <- prior D"), ("W", "W", "W <- prior W"), ("M", "M", "M <- prior M"),
             ("London 02:00-08:00", "Asia 19:00-02:00", "London <- Asia"), ("RTH 09:30-16:00", "London 02:00-08:00", "RTH <- London"),
             ("RTH 09:30-16:00", "Asia 19:00-02:00", "RTH <- Asia"), ("RTH 09:30-16:00", "RTH 09:30-16:00", "RTH <- prior RTH")]
    rows = []
    for t, p, name in pairs:
        rows += seq_table(C[t], C[p], name)
    pd.DataFrame(rows).to_csv(OUT / "statmap_seq.csv", index=False, float_format="%.4f")
    pd.DataFrame(LIVE).to_csv(OUT / "statmap_live.csv", index=False, float_format="%.4f")
    pd.concat([c.assign(kind=k) for k, c in C.items()]).to_parquet(OUT / "statmap_candles_cond.parquet")
    print("done")


if __name__ == "__main__":
    main()
