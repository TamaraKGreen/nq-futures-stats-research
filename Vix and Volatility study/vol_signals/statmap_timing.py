"""When is the high / low made - and, knowing only what has happened so far, will the current extreme hold? (NQ)

    python "Vix and Volatility study/vol_signals/statmap_timing.py"

1) Futures day (18:00-17:00): which part of the day made the high and the low (Asia 18-02, London 02-08,
   pre-NY 08-09:30, RTH first hour 09:30-10:30, RTH rest 10:30-16:00, close 16-17), alone and jointly, by regime.
2) RTH: 15-minute bucket of the session high and low, by regime.
3) Extreme holds: at 10%, 20% ... 90% of a candle's minutes (4H, D, W, Asia, London, RTH), the high (low) so far is
   the final high (low) - by how long ago it was set (share of the elapsed time) and how far price is from it, in
   units of that candle's walk-forward dist median (the StatMap level, known at the open). If it does not hold, the
   median further extension beyond it (same units).
Regime = VIX/VIX3M at the prior close. dev = to 2022, oot = 2023 on.
Outputs: results/timing_day_parts.csv, results/timing_rth_buckets.csv, results/timing_holds.csv.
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
from vol_signals.statmap_split import make_candles, walk  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
KINDS = ["4H", "D", "W", "Asia 19:00-02:00", "London 02:00-08:00", "RTH 09:30-16:00"]
SHORT = {"Asia 19:00-02:00": "Asia", "London 02:00-08:00": "London", "RTH 09:30-16:00": "RTH"}
CHECKS = np.round(np.arange(0.1, 0.91, 0.1), 1)
AGE = [0, 0.33, 0.67, 1.01]
AGE_L = ["set in first third of elapsed time", "set in middle third", "set in last third (recent)"]
DIST = [0, 0.1, 0.25, 0.5, 1.0, 99]
DIST_L = ["<0.1", "0.1-0.25", "0.25-0.5", "0.5-1", ">1"]


def period(t):
    return np.where(t.dt.tz_localize(None) <= pd.Timestamp("2022-12-31 23:59"), "dev", "oot")


def day_part(m):
    return np.select([(m >= 1080) | (m < 120), m < 480, m < 570, m < 630, m < 960], ["Asia 18-02", "London 02-08", "pre-NY 08-09:30", "RTH 1st hour", "RTH 10:30-16"], "close 16-17")


def holds_rows(a, d, kind):
    H, L, Cl = d.high.to_numpy(), d.low.to_numpy(), d.close.to_numpy()
    rows = []
    per = period(a.t0)
    for k, r in enumerate(a.itertuples()):
        h, l, c = H[r.i0:r.i1 + 1], L[r.i0:r.i1 + 1], Cl[r.i0:r.i1 + 1]
        n = len(h)
        unit = r.d50
        if not unit or unit <= 0:
            continue
        ch, cl = np.maximum.accumulate(h), np.minimum.accumulate(l)
        for f in CHECKS:
            i = max(1, int(n * f) - 1)
            ih = int(np.argmax(h[:i + 1]))
            il = int(np.argmin(l[:i + 1]))
            rest_h = h[i + 1:].max() if i + 1 < n else -np.inf
            rest_l = l[i + 1:].min() if i + 1 < n else np.inf
            for side, ext, age_i, dist, holds, beyond in (
                    ("high", ch[i], ih, (ch[i] - c[i]) / unit, rest_h <= ch[i], max(0.0, rest_h - ch[i]) / unit),
                    ("low", cl[i], il, (c[i] - cl[i]) / unit, rest_l >= cl[i], max(0.0, cl[i] - rest_l) / unit)):
                rows.append((kind, per[k], r.reg, f, side, age_i / (i + 1), dist, holds, beyond))
    return pd.DataFrame(rows, columns=["kind", "per", "reg", "check", "side", "age", "dist", "holds", "beyond"])


def summarise_holds(x):
    x = x.copy()
    x["age_b"] = pd.cut(x.age, AGE, labels=AGE_L, right=False)
    x["dist_b"] = pd.cut(x.dist, DIST, labels=DIST_L, right=False)
    out = []
    for keys, g in x.groupby(["kind", "check", "side"]):
        for feat, sub in [("all", [("all", g)]), ("age", list(g.groupby("age_b", observed=True))), ("dist", list(g.groupby("dist_b", observed=True))),
                          ("regime", list(g.groupby("reg")))]:
            for val, q in sub:
                r = dict(kind=keys[0], check=keys[1], side=keys[2], feature=feat, value=(REG[val] if feat == "regime" and val >= 0 else str(val)))
                for p in ("dev", "oot"):
                    z = q[q.per == p]
                    r[f"n_{p}"] = len(z)
                    r[f"holds_{p}"] = z.holds.mean() if len(z) else np.nan
                    br = z.loc[~z.holds, "beyond"]
                    r[f"median_extension_if_broken_{p}"] = br.median() if len(br) else np.nan
                out.append(r)
        # age x distance grid
        for (ab, db), q in g.groupby(["age_b", "dist_b"], observed=True):
            r = dict(kind=keys[0], check=keys[1], side=keys[2], feature="age x dist", value=f"{ab} | dist {db}")
            for p in ("dev", "oot"):
                z = q[q.per == p]
                r[f"n_{p}"] = len(z)
                r[f"holds_{p}"] = z.holds.mean() if len(z) else np.nan
                br = z.loc[~z.holds, "beyond"]
                r[f"median_extension_if_broken_{p}"] = br.median() if len(br) else np.nan
            out.append(r)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx = index_asof()
    d = load_15y(["nq"]).sort_values("ts").reset_index(drop=True)
    mins = (d.ts.dt.hour * 60 + d.ts.dt.minute).to_numpy()
    rows_h = []
    for kind in KINDS:
        print(kind, "...")
        a = walk(add_vol(make_candles(d, kind), "nq", idx))
        if kind == "D":
            H, L = d.high.to_numpy(), d.low.to_numpy()
            parts = []
            for r in a.itertuples():
                ih = r.i0 + int(np.argmax(H[r.i0:r.i1 + 1]))
                il = r.i0 + int(np.argmin(L[r.i0:r.i1 + 1]))
                parts.append((r.t0, r.reg, mins[ih], mins[il], r.C > r.O))
            p = pd.DataFrame(parts, columns=["t0", "reg", "mh", "ml", "bull"])
            p["high_part"], p["low_part"] = day_part(p.mh), day_part(p.ml)
            p["per"] = period(p.t0)
            res = []
            for reg in (0, 1, 2, "all"):
                q0 = p if reg == "all" else p[p.reg == reg]
                for per in ("dev", "oot"):
                    q = q0[q0.per == per]
                    for col in ("high_part", "low_part"):
                        for v, s in q[col].value_counts(normalize=True).items():
                            res.append(dict(regime=REG[reg] if reg != "all" else "all", period=per, what=col, part=v, share=s, n=len(q)))
                    jt = pd.crosstab(q.high_part, q.low_part, normalize=True).stack()
                    for (hp, lp), s in jt.items():
                        res.append(dict(regime=REG[reg] if reg != "all" else "all", period=per, what="joint high|low", part=f"{hp} | {lp}", share=s, n=len(q)))
            pd.DataFrame(res).to_csv(OUT / "timing_day_parts.csv", index=False, float_format="%.4f")
        if kind == "RTH 09:30-16:00":
            H, L = d.high.to_numpy(), d.low.to_numpy()
            b = []
            for r in a.itertuples():
                ih = r.i0 + int(np.argmax(H[r.i0:r.i1 + 1]))
                il = r.i0 + int(np.argmin(L[r.i0:r.i1 + 1]))
                b.append((r.t0, r.reg, (mins[ih] - 570) // 15, (mins[il] - 570) // 15))
            bb = pd.DataFrame(b, columns=["t0", "reg", "bh", "bl"])
            bb["per"] = period(bb.t0)
            res = []
            for reg in (0, 1, 2, "all"):
                q0 = bb if reg == "all" else bb[bb.reg == reg]
                for per in ("dev", "oot"):
                    q = q0[q0.per == per]
                    for k in range(26):
                        t = 570 + 15 * k
                        res.append(dict(regime=REG[reg] if reg != "all" else "all", period=per, bucket=f"{t // 60:02d}:{t % 60:02d}",
                                        high=(q.bh == k).mean(), low=(q.bl == k).mean(), n=len(q)))
            pd.DataFrame(res).to_csv(OUT / "timing_rth_buckets.csv", index=False, float_format="%.4f")
        rows_h += summarise_holds(holds_rows(a, d, SHORT.get(kind, kind)))
    pd.DataFrame(rows_h).to_csv(OUT / "timing_holds.csv", index=False, float_format="%.4f")
    print("done")


if __name__ == "__main__":
    main()
