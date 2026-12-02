"""Directional bias from known information: higher-timeframe context, alignment, RTH open location, 4H blocks,
VIX signals and combinations (NQ).

    python "Vix and Volatility study/vol_signals/bias_study.py"

Per candle (4H, RTH, D, W, M; overnight 18:00-09:30 for RTH context), with walk-forward StatMap levels:
  bullish, first manip-median touch up, low formed first, and the Q2 signal (Q2 broke only the Q1 high / low) with its
  follow-through (second half makes a new high / new low).
Studies (each a set of groupings; every group reports dev = to 2022 and oot = 2023 on):
  1 HTF position   where the lower candle opens within the higher candle's levels (4H in D, RTH in D, D in W, W in M)
  2 HTF state      the higher candle so far when the lower one opens: one-sided up / down / two-sided / neither, and
                   its Q2 signal if its first half is over
  5 RTH open       vs prior RTH range, position in the overnight range, gap from the prior RTH close (in RTH manip
                   medians), overnight direction
  6 combos         Q2 signal x regime x HTF side; prior candle direction x HTF side x regime
  7 4H blocks      by 4H start time
  11 VIX filters   tech stress (VXN/VIX >= 1.37), VIX/VIX3M back below 1 within 5 days, regime - for D, RTH, 4H
Output: results/bias_study.csv.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY.parent))
sys.path.insert(0, str(STUDY))
from research.scripts.build_15y import load_15y  # noqa: E402
from vol_signals.signals import load_features  # noqa: E402
from vol_signals.statmap_study import index_asof, add_vol, REG, _first  # noqa: E402
import vol_signals.statmap_split as sp  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
sp.SESS["ON 18:00-09:30"] = (1080, 570)
RTH = "RTH 09:30-16:00"


def period(t):
    return np.where(t.dt.tz_localize(None) <= pd.Timestamp("2022-12-31 23:59"), "dev", "oot")


def enrich(a, d):
    """Outcomes and structure for each candle (levels from walk())."""
    H, L = d.high.to_numpy(), d.low.to_numpy()
    out = []
    for r in a.itertuples():
        h, l = H[r.i0:r.i1 + 1], L[r.i0:r.i1 + 1]
        n = len(h)
        eu, ed = _first(h >= r.O + r.m50), _first(l <= r.O - r.m50)
        first = np.nan if not np.isfinite(min(eu, ed)) or eu == ed else float(eu < ed)
        e1, e2 = n // 4, n // 2
        q2 = "n/a"
        nh = nl = np.nan
        if e1 > 0 and e2 > e1 and e2 < n:
            q1h, q1l = h[:e1].max(), l[:e1].min()
            up, dn = h[e1:e2].max() > q1h, l[e1:e2].min() < q1l
            q2 = "Q2 broke Q1 high only" if up and not dn else "Q2 broke Q1 low only" if dn and not up else "Q2 broke both" if up else "Q2 broke neither"
            nh, nl = float(h[e2:].max() > h[:e2].max()), float(l[e2:].min() < l[:e2].min())
        out.append(dict(first_up=first, low_first=int(np.argmin(l)) < int(np.argmax(h)), q2=q2, h2_new_high=nh, h2_new_low=nl,
                        i_half=r.i0 + e2))
    e = pd.DataFrame(out, index=a.index)
    a = pd.concat([a, e], axis=1)
    a["bull"] = a.C > a.O
    a["per"] = period(a.t0)
    a["block"] = a.t0.dt.hour
    return a


def outcomes(q):
    up_only = q[q.q2 == "Q2 broke Q1 high only"]
    dn_only = q[q.q2 == "Q2 broke Q1 low only"]
    return {"bullish": q.bull.mean(), "first manip up": q.first_up.mean(), "low formed first": q.low_first.mean(),
            "Q2 up-only -> new high in H2": up_only.h2_new_high.mean() if len(up_only) else np.nan,
            "Q2 up-only -> new low in H2": up_only.h2_new_low.mean() if len(up_only) else np.nan,
            "Q2 down-only -> new low in H2": dn_only.h2_new_low.mean() if len(dn_only) else np.nan,
            "Q2 down-only -> new high in H2": dn_only.h2_new_high.mean() if len(dn_only) else np.nan,
            "n Q2 up-only": len(up_only), "n Q2 down-only": len(dn_only)}


def table(x, study, kind, feats, rows):
    """feats: list of column names (single) or tuples (combination)."""
    for f in feats:
        cols = list(f) if isinstance(f, tuple) else [f]
        groups = [(("ALL",), x)] + list(x.groupby(cols, observed=True))
        for key, g in groups:
            key = key if isinstance(key, tuple) else (key,)
            r = dict(study=study, kind=kind, feature=" x ".join(cols) if key != ("ALL",) else "ALL (base rate)",
                     value=" | ".join(str(k) for k in key))
            for p in ("dev", "oot"):
                q = g[g.per == p]
                r[f"n_{p}"] = len(q)
                for k, v in (outcomes(q).items() if len(q) else []):
                    r[f"{k} | {p}"] = v
            rows.append(r)


def band(pos, lv_m50, lv_d75):
    return np.select([pos <= -lv_d75, pos <= -lv_m50, pos < lv_m50, pos < lv_d75], ["below HTF -dist75", "HTF -manip med..-dist75",
                                                                                     "inside HTF manip medians", "HTF +manip med..+dist75"], "above HTF +dist75")


def htf_context(ltf, htf, H, L):
    """Known at the lower candle's open: its position within the higher candle's levels and the higher candle so far."""
    hi0 = htf.i0.to_numpy()
    j = np.searchsorted(hi0, ltf.i0.to_numpy(), side="right") - 1
    rows = []
    for k, r in enumerate(ltf.itertuples()):
        jj = j[k]
        if jj < 0:
            rows.append({})
            continue
        u = htf.iloc[jj]
        if r.i0 > u.i1:
            rows.append({})
            continue
        pos = r.O - u.O
        if r.i0 > u.i0:
            sh, sl = H[u.i0:r.i0].max(), L[u.i0:r.i0].min()
        else:
            sh, sl = u.O, u.O
        upx, dnx = sh - u.O, u.O - sl
        so_far = ("HTF one-sided up so far" if upx >= u.d75 and dnx < u.m50 else "HTF one-sided down so far" if dnx >= u.d75 and upx < u.m50
                  else "HTF two-sided so far" if upx >= u.m50 and dnx >= u.m50 else "HTF quiet so far")
        rows.append(dict(htf_band=str(band(np.array([pos]), u.m50, u.d75)[0]), htf_side="above HTF open" if pos >= 0 else "below HTF open",
                         htf_state=so_far, htf_q2=(u.q2 if r.i0 >= u.i_half else "HTF first half not over")))
    return pd.DataFrame(rows, index=ltf.index)


def vix_flags(idx_dates):
    f = load_features()
    out = pd.DataFrame(index=f.index)
    out["tech"] = np.where(f["VXN/VIX"] >= 1.37, "tech stress (VXN/VIX >= 1.37)", "no tech stress")
    r = f["VIX/VIX3M"]
    back = (r < 1) & (r.shift(1) >= 1)
    recent = back.astype(float).rolling(5, min_periods=1).max() > 0
    out["recoil"] = np.where(recent, "VIX/VIX3M back below 1 in last 5 days", "no recent flip back below 1")
    out.index = (out.index + pd.Timedelta(hours=16, minutes=15)).tz_localize("America/New_York")
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    idx = index_asof()
    d = load_15y(["nq"]).sort_values("ts").reset_index(drop=True)
    H, L = d.high.to_numpy(), d.low.to_numpy()
    C = {}
    for kind in ["4H", "D", "W", "M", RTH, "ON 18:00-09:30"]:
        print(kind, "...")
        a = sp.walk(add_vol(sp.make_candles(d, kind), "nq", idx))
        C[kind] = enrich(a, d)
    vf = vix_flags(None)
    for k in C:
        C[k] = pd.merge_asof(C[k].sort_values("t0"), vf, left_on="t0", right_index=True, direction="backward")
        C[k]["regime"] = C[k].reg.map(lambda v: REG[v] if v >= 0 else "n/a")
        C[k]["prior_dir"] = np.where(C[k].bull.shift(1), "prior bullish", "prior bearish")
    rows = []
    # 1 + 2: HTF position and state
    for lk, hk in (("4H", "D"), (RTH, "D"), ("D", "W"), ("W", "M")):
        x = C[lk].copy()
        x = pd.concat([x, htf_context(x, C[hk].reset_index(drop=True), H, L)], axis=1).dropna(subset=["htf_band"])
        name = f"{'RTH' if lk == RTH else lk} in {hk}"
        table(x, "1 HTF position", name, ["htf_band", "htf_side"], rows)
        table(x, "2 HTF state", name, ["htf_state", "htf_q2", ("htf_q2", "htf_side")], rows)
        if lk in ("4H", RTH):
            table(x, "6 combos", name, [("q2", "regime", "htf_side"), ("prior_dir", "htf_side", "regime"), ("q2", "htf_state")], rows)
    # 5: RTH open location
    r = C[RTH].copy()
    pr = r.shift(1)
    rng = (pr.H - pr.L).replace(0, np.nan)
    r["open_vs_prior_rth"] = np.select([r.O > pr.H, (r.O - pr.L) / rng >= 0.5, r.O >= pr.L], ["above prior RTH high", "upper half of prior RTH",
                                                                                             "lower half of prior RTH"], "below prior RTH low")
    gap = (r.O - pr.C) / r.m50
    r["gap"] = pd.cut(gap, [-99, -2, -1, -0.25, 0.25, 1, 2, 99], labels=["gap down > 2 manip med", "gap down 1-2", "gap down 0.25-1", "flat (within 0.25)",
                                                                        "gap up 0.25-1", "gap up 1-2", "gap up > 2 manip med"])
    on = C["ON 18:00-09:30"].copy()
    on["sess"] = on.t0.dt.tz_localize(None).dt.normalize() + pd.Timedelta(days=1)
    r["sess"] = r.t0.dt.tz_localize(None).dt.normalize()
    m = r.merge(on[["sess", "O", "H", "L"]].rename(columns={"O": "onO", "H": "onH", "L": "onL"}), on="sess", how="left")
    onr = (m.onH - m.onL).replace(0, np.nan)
    m["on_pos"] = pd.cut((m.O - m.onL) / onr, [-1, 0.25, 0.5, 0.75, 2], labels=["open in bottom quarter of overnight", "open in lower-mid overnight",
                                                                              "open in upper-mid overnight", "open in top quarter of overnight"])
    m["on_dir"] = np.where(m.O >= m.onO, "overnight up (open above 18:00 open)", "overnight down")
    table(m, "5 RTH open", "RTH", ["open_vs_prior_rth", "gap", "on_pos", "on_dir", ("on_dir", "open_vs_prior_rth")], rows)
    # 7: 4H blocks
    table(C["4H"], "7 4H blocks", "4H", ["block", ("block", "regime")], rows)
    # 11: VIX filters
    for k, nm in (("D", "D"), (RTH, "RTH"), ("4H", "4H")):
        table(C[k], "11 VIX filters", nm, ["tech", "recoil", "regime", ("tech", "regime")], rows)
    pd.DataFrame(rows).to_csv(OUT / "bias_study.csv", index=False, float_format="%.4f")
    print("done")


if __name__ == "__main__":
    main()
