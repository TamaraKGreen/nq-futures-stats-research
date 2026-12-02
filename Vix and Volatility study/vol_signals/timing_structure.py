"""Candle / session structure: when the high and low form (order, half, quarter), the "Q2 break" signal and IB-style
breaks - for every candle and session, plus the exact Noon Curve (08:00-16:00) and RTH IB (09:30-10:30) set-ups. NQ.

    python "Vix and Volatility study/vol_signals/timing_structure.py"

Kinds: 4H, D, W, M candles; Asia, London, RTH, NY futures sessions; "Noon TBR 08:00-16:00".
Each candle is cut into quarters by its own minutes (for the Noon TBR: 08-10, 10-12, 12-14, 14-16).
  order          high first / low first, x bullish / bearish
  halves         high and low in opposite halves / both first half / both second half
  quarters       quarter of the high x quarter of the low (4 x 4)
  Q2 signal      at the halfway point: Q2 broke the Q1 high only / Q1 low only / both / neither (known then);
                 outcome = first half holds the low and second half makes the high, or the reverse (among candles with
                 the extremes in opposite halves), and P(second half makes a new high / a new low)
  Q1 as IB       the first quarter's range; after it: P(break the Q1 high / low) by the halfway point and by the end,
                 conditioned on Q1 close vs Q1 midpoint and on which Q1 extreme printed last
  RTH IB exact   09:30-10:30, first post-IB bar opens inside the IB; breaks by 12:00 and by 16:00 (nqstats rules)
Regime = VIX/VIX3M at the prior close; dev = to 2022, oot = 2023 on. Output: results/timing_structure.csv (long).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY.parent))
sys.path.insert(0, str(STUDY))
from research.scripts.build_15y import load_15y  # noqa: E402
from vol_signals.statmap_study import index_asof, add_vol, REG  # noqa: E402
import vol_signals.statmap_split as sp  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
sp.SESS["Noon TBR 08:00-16:00"] = (480, 960)
KINDS = ["4H", "D", "W", "M", "Asia 19:00-02:00", "London 02:00-08:00", "RTH 09:30-16:00", "NY futures 08:00-17:00", "Noon TBR 08:00-16:00"]


def period(t):
    return np.where(t.dt.tz_localize(None) <= pd.Timestamp("2022-12-31 23:59"), "dev", "oot")


def per_candle(c, d, kind):
    H, L, O, Cl = d.high.to_numpy(), d.low.to_numpy(), d.open.to_numpy(), d.close.to_numpy()
    mins = (d.ts.dt.hour * 60 + d.ts.dt.minute).to_numpy()
    rows = []
    for r in c.itertuples():
        s = slice(r.i0, r.i1 + 1)
        h, l, o, cl, m = H[s], L[s], O[s], Cl[s], mins[s]
        n = len(h)
        if kind == "Noon TBR 08:00-16:00":
            q = np.clip((m - 480) // 120, 0, 3)
        else:
            q = np.minimum(np.arange(n) * 4 // n, 3)
        ih, il = int(np.argmax(h)), int(np.argmin(l))
        e1, e2 = np.searchsorted(q, 1), np.searchsorted(q, 2)  # end of Q1, end of Q2 (first index of next quarter)
        if e1 == 0 or e2 <= e1 or e2 >= n:
            continue
        q1h, q1l = h[:e1].max(), l[:e1].min()
        q2h, q2l = h[e1:e2].max(), l[e1:e2].min()
        h1h, h1l = h[:e2].max(), l[:e2].min()
        rest_h, rest_l = h[e2:].max(), l[e2:].min()
        after_h, after_l = h[e1:].max(), l[e1:].min()
        q1_last_high = int(np.argmax(h[:e1])) > int(np.argmin(l[:e1]))
        rows.append(dict(t0=r.t0, reg=r.reg, bull=r.C > r.O, high_first=ih < il, qh=int(q[ih]), ql=int(q[il]),
                         q2_up=q2h > q1h, q2_dn=q2l < q1l, h2_new_high=rest_h > h1h, h2_new_low=rest_l < h1l,
                         q1_close_above_mid=cl[e1 - 1] >= (q1h + q1l) / 2, q1_low_first=q1_last_high,
                         brk_hi_mid=h[e1:e2].max() > q1h, brk_lo_mid=l[e1:e2].min() < q1l,
                         brk_hi_end=after_h > q1h, brk_lo_end=after_l < q1l))
    x = pd.DataFrame(rows)
    x["per"] = period(x.t0)
    x["halves"] = np.select([(x.qh <= 1) & (x.ql <= 1), (x.qh >= 2) & (x.ql >= 2)], ["both in first half", "both in second half"], "opposite halves")
    x["q2"] = np.select([x.q2_up & ~x.q2_dn, x.q2_dn & ~x.q2_up, x.q2_up & x.q2_dn], ["Q2 broke Q1 high only", "Q2 broke Q1 low only", "Q2 broke both"], "Q2 broke neither")
    return x


def rth_ib(d, c):
    """nqstats IB rules on RTH: IB 09:30-10:30, first post-IB bar opens inside it; breaks by 12:00 and 16:00."""
    H, L, O, Cl = d.high.to_numpy(), d.low.to_numpy(), d.open.to_numpy(), d.close.to_numpy()
    mins = (d.ts.dt.hour * 60 + d.ts.dt.minute).to_numpy()
    rows = []
    for r in c.itertuples():
        s = slice(r.i0, r.i1 + 1)
        h, l, o, cl, m = H[s], L[s], O[s], Cl[s], mins[s]
        ib = m < 630
        post = m >= 630
        if ib.sum() < 50 or post.sum() < 100:
            continue
        ibh, ibl = h[ib].max(), l[ib].min()
        k = np.argmax(post)
        if not (ibl <= o[k] <= ibh):
            continue
        noon = post & (m < 720)
        rows.append(dict(t0=r.t0, reg=r.reg, close_above_mid=cl[ib][-1] >= (ibh + ibl) / 2,
                         low_first=int(np.argmin(l[ib])) < int(np.argmax(h[ib])),
                         hi_noon=h[noon].max() > ibh, lo_noon=l[noon].min() < ibl, hi_end=h[post].max() > ibh, lo_end=l[post].min() < ibl))
    x = pd.DataFrame(rows)
    x["per"] = period(x.t0)
    return x


def emit(rows, kind, reg, section, name, q, cols):
    r = dict(kind=kind, regime=reg, section=section, name=name)
    for p in ("dev", "oot"):
        z = q[q.per == p]
        r[f"n_{p}"] = len(z)
        for cname, fn in cols.items():
            v = fn(z) if len(z) else np.nan
            r[f"{cname}_{p}"] = float(v) if v is not None and v == v else np.nan
    rows.append(r)


def summarise(x, kind):
    rows = []
    for reg in ("all", 0, 1, 2):
        g = x if reg == "all" else x[x.reg == reg]
        rn = "all" if reg == "all" else REG[reg]
        if len(g) < 40:
            continue
        for hf in (True, False):
            for b in (True, False):
                emit(rows, kind, rn, "order", f"{'high' if hf else 'low'} first & {'bullish' if b else 'bearish'}", g,
                     {"share": lambda z, hf=hf, b=b: ((z.high_first == hf) & (z.bull == b)).mean()})
        for v in ("opposite halves", "both in first half", "both in second half"):
            emit(rows, kind, rn, "halves", v, g, {"share": lambda z, v=v: (z.halves == v).mean()})
        for qh in range(4):
            for ql in range(4):
                emit(rows, kind, rn, "quarters", f"high Q{qh + 1} | low Q{ql + 1}", g, {"share": lambda z, a=qh, b=ql: ((z.qh == a) & (z.ql == b)).mean()})
        for qq in range(4):
            emit(rows, kind, rn, "quarter of extreme", f"Q{qq + 1}", g, {"high": lambda z, a=qq: (z.qh == a).mean(), "low": lambda z, a=qq: (z.ql == a).mean()})
        emit(rows, kind, rn, "quarter of extreme", "Q1 sets the high or the low", g, {"high": lambda z: ((z.qh == 0) | (z.ql == 0)).mean()})
        for v in ("Q2 broke Q1 high only", "Q2 broke Q1 low only", "Q2 broke both", "Q2 broke neither"):
            sub = g[g.q2 == v]
            opp = sub[sub.halves == "opposite halves"]
            emit(rows, kind, rn, "Q2 signal", v, sub, {
                "low_1st_half_high_2nd": lambda z: ((z.halves == "opposite halves") & (z.ql <= 1) & (z.qh >= 2)).sum() / max(1, (z.halves == "opposite halves").sum()),
                "high_1st_half_low_2nd": lambda z: ((z.halves == "opposite halves") & (z.qh <= 1) & (z.ql >= 2)).sum() / max(1, (z.halves == "opposite halves").sum()),
                "h2_new_high": lambda z: z.h2_new_high.mean(), "h2_new_low": lambda z: z.h2_new_low.mean(), "bullish": lambda z: z.bull.mean()})
        cond = [("all", g), ("Q1 closed above its midpoint", g[g.q1_close_above_mid]), ("Q1 closed below its midpoint", g[~g.q1_close_above_mid]),
                ("Q1 low first, high last", g[g.q1_low_first]), ("Q1 high first, low last", g[~g.q1_low_first]),
                ("above mid + low first", g[g.q1_close_above_mid & g.q1_low_first]), ("below mid + high first", g[~g.q1_close_above_mid & ~g.q1_low_first])]
        for nm, sub in cond:
            emit(rows, kind, rn, "Q1 as IB", nm, sub, {"break_high_by_half": lambda z: z.brk_hi_mid.mean(), "break_low_by_half": lambda z: z.brk_lo_mid.mean(),
                                                       "break_high_by_end": lambda z: z.brk_hi_end.mean(), "break_low_by_end": lambda z: z.brk_lo_end.mean(),
                                                       "either_by_end": lambda z: (z.brk_hi_end | z.brk_lo_end).mean()})
    return rows


def summarise_ib(x):
    rows = []
    for reg in ("all", 0, 1, 2):
        g = x if reg == "all" else x[x.reg == reg]
        rn = "all" if reg == "all" else REG[reg]
        cond = [("all", g), ("IB closed above mid", g[g.close_above_mid]), ("IB closed below mid", g[~g.close_above_mid]),
                ("IB low first, high last", g[g.low_first]), ("IB high first, low last", g[~g.low_first]),
                ("above mid + low first", g[g.close_above_mid & g.low_first]), ("below mid + high first", g[~g.close_above_mid & ~g.low_first])]
        for nm, sub in cond:
            emit(rows, "RTH IB 09:30-10:30", rn, "RTH IB exact", nm, sub, {"break_high_by_noon": lambda z: z.hi_noon.mean(), "break_low_by_noon": lambda z: z.lo_noon.mean(),
                                                                           "break_high_by_close": lambda z: z.hi_end.mean(), "break_low_by_close": lambda z: z.lo_end.mean(),
                                                                           "either_by_close": lambda z: (z.hi_end | z.lo_end).mean()})
    return rows


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx = index_asof()
    d = load_15y(["nq"]).sort_values("ts").reset_index(drop=True)
    rows = []
    for kind in KINDS:
        print(kind, "...")
        c = add_vol(sp.make_candles(d, kind), "nq", idx)
        x = per_candle(c, d, kind)
        rows += summarise(x, kind)
        if kind == "RTH 09:30-16:00":
            rows += summarise_ib(rth_ib(d, c))
    pd.DataFrame(rows).to_csv(OUT / "timing_structure.csv", index=False, float_format="%.4f")
    print("done")


if __name__ == "__main__":
    main()
