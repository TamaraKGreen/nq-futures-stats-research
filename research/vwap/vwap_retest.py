"""
VWAP retest after the first 30 minutes of RTH, tested on 15 years of 1-minute data.

Claim checked (edgeful, NQ, 249 sessions 2025-12-11 -> 2026-12-10): at 10:00 ET note whether NQ is above or below
the RTH VWAP; NQ trades back to VWAP before the close in 95.6% of sessions (above 94.5%, below 96.7%); 205 of 249
(82%) had retested by 11:00, 47 of them in the 10:00 minute.

Rules here
  - RTH VWAP anchored at the 09:30 bar, typical price (H+L+C)/3 x volume. Bars are labelled by their start minute.
  - At 10:00: close of the 09:59 bar vs VWAP through that bar.
  - Retest: the first bar from 10:00 onward whose range contains VWAP (VWAP including that bar, as a chart shows
    it). Also reported with VWAP through the previous bar (no look-ahead).
  - Through the 15:59 bar (RTH close). GC uses COMEX hours: 08:20 anchor, checked at 08:50, close 13:30.
  - Session VWAP variant: anchored at 18:00 (start of the CME day).
Baselines, to see whether VWAP itself pulls price back or it is just near price and moving towards it:
  frozen   the 10:00 VWAP value held fixed for the rest of the day
  mirror   a fixed level the same distance from the 10:00 price on the other side
  donor    another session's 10:00-onward path (same year), re-anchored on this 10:00 price and scaled by the ratio of
           the two sessions' 09:30-10:00 ranges, tested against this session's frozen 10:00 VWAP
Outputs: research/output/vwap_retest/sessions_<sym>.csv, summary tables printed and written to README.md (by hand)
Run from the repo root: python3 research/vwap/vwap_retest.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import numpy as np
import pandas as pd
from numba import njit

from research.ranges.break_context.build import load_symbol

OUT = Path(__file__).resolve().parents[2] / "research" / "output" / "vwap_retest"
OUT.mkdir(parents=True, exist_ok=True)
HOURS = {"nq": (570, 600, 960), "es": (570, 600, 960), "gc": (500, 530, 810)}   # anchor, check, close (minute of day)
SEED = 5


@njit(cache=True)
def first_touch(H, L, lvl, i0, i1):
    """First index in [i0, i1) whose bar range contains lvl[k] (lvl is per bar), else -1."""
    for k in range(i0, i1):
        if L[k] <= lvl[k] <= H[k]:
            return k
    return -1


def run(sym):
    df, ok, _, _ = load_symbol(sym)
    a, chk, cls = HOURS[sym]
    mod = df["mod"].to_numpy()
    H, L, C, V = (df[c].to_numpy(np.float64) for c in ("high", "low", "close", "volume"))
    tp = (H + L + C) / 3
    sess = df.sess.to_numpy()
    rows, paths = [], {}
    for s, idx in pd.Series(np.arange(len(df))).groupby(sess).groups.items():
        if s not in ok:
            continue
        idx = np.asarray(idx)
        m = mod[idx]
        r = idx[(m >= a) & (m < cls)]
        if len(r) < 0.95 * (cls - a) or mod[r[0]] != a:
            continue
        rm = mod[r]
        pre = np.flatnonzero(rm < chk)
        post = np.flatnonzero(rm >= chk)
        if len(pre) < 25 or len(post) < 0.9 * (cls - chk) or rm[post[0]] != chk:
            continue
        h, l, c, v, t = H[r], L[r], C[r], V[r], tp[r]
        cv = np.cumsum(v)
        vw = np.cumsum(t * v) / np.where(cv > 0, cv, np.nan)
        vw_prev = np.r_[np.nan, vw[:-1]]
        # session VWAP (from 18:00)
        sv_all = np.cumsum(tp[idx] * V[idx]) / np.maximum(np.cumsum(V[idx]), 1)
        svw = sv_all[np.searchsorted(idx, r)]
        k10 = pre[-1]
        p10, v10, sv10 = c[k10], vw[k10], svw[k10]
        orw = h[:k10 + 1].max() - l[:k10 + 1].min()
        i0, i1 = post[0], len(r)
        tmin = rm - chk                                                 # minutes after 10:00 (by clock)
        def tt(lvl):                                                    # noqa: E306
            k = first_touch(h, l, lvl, i0, i1)
            return float(tmin[k]) if k >= 0 else np.nan
        frozen = np.full(len(r), v10)
        mirror = np.full(len(r), 2 * p10 - v10)
        k_vw = first_touch(h, l, vw, i0, i1)
        # excursion away from VWAP before the retest (or to the close)
        stop = k_vw if k_vw >= 0 else i1
        side = 1 if p10 > v10 else (-1 if p10 < v10 else 0)
        if side == 1:
            exc = max(0.0, (h[i0:stop] - vw[i0:stop]).max()) if stop > i0 else 0.0
        elif side == -1:
            exc = max(0.0, (vw[i0:stop] - l[i0:stop]).max()) if stop > i0 else 0.0
        else:
            exc = 0.0
        rows.append(dict(sess=s, p10=p10, v10=v10, side=side, d_pts=abs(p10 - v10), orw=orw,
                         t_vwap=float(tmin[k_vw]) if k_vw >= 0 else np.nan,
                         t_vwap_prev=tt(np.where(np.isnan(vw_prev), np.inf, vw_prev)),
                         t_frozen=tt(frozen), t_mirror=tt(mirror),
                         s_side=1 if p10 > sv10 else -1, s_d_pts=abs(p10 - sv10), t_svwap=tt(svw),
                         exc_pts=exc, dayrng=h.max() - l.min()))
        paths[s] = (tmin[i0:i1], h[i0:i1] - p10, l[i0:i1] - p10, orw, t[i0:i1] - p10, v[i0:i1],
                    (t[:k10 + 1] * v[:k10 + 1]).sum(), v[:k10 + 1].sum())
    e = pd.DataFrame(rows)
    # donor baseline: another session of the same year, path re-anchored on this 10:00 price, scaled by OR width
    rng = np.random.default_rng(SEED)
    e["t_donor"] = np.nan
    e["t_donor_dyn"] = np.nan
    for _, idx in e.groupby(e.sess.dt.year).groups.items():
        idx = np.asarray(idx)
        p = rng.permutation(len(idx))
        don = dict(zip(idx[p], idx[np.roll(p, 1)]))
        for i, j in don.items():
            ti, hi_, lo_, ow, tpd, vd, _, v0d = paths[e.sess[j]]
            _, _, _, _, _, _, pv0i, v0i = paths[e.sess[i]]
            sc = e.orw[i] / ow if ow > 0 else np.nan
            if not np.isfinite(sc):
                continue
            hh, ll = e.p10[i] + hi_ * sc, e.p10[i] + lo_ * sc
            k = first_touch(hh, ll, np.full(len(hh), e.v10[i]), 0, len(hh))
            e.loc[i, "t_donor"] = float(ti[k]) if k >= 0 else np.nan
            # dynamic: this session's first 30 minutes + the donor's continuation, VWAP recomputed along the way
            vs = v0i / v0d if v0d > 0 else 1.0
            vv = vd * vs
            vw = (pv0i + np.cumsum((e.p10[i] + tpd * sc) * vv)) / (v0i + np.cumsum(vv))
            k = first_touch(hh, ll, vw, 0, len(hh))
            e.loc[i, "t_donor_dyn"] = float(ti[k]) if k >= 0 else np.nan
    e["symbol"] = sym
    e.to_csv(OUT / f"sessions_{sym}.csv", index=False, float_format="%.4f")
    return e


def rates(e, col, by=None):
    close = HOURS[e.symbol.iloc[0]][2] - HOURS[e.symbol.iloc[0]][1]
    f = pd.DataFrame({"n": 1, "10:00 minute": (e[col] == 0) * 100, "by 10:30": (e[col] < 30) * 100,
                      "by 11:00": (e[col] < 60) * 100, "by 12:00": (e[col] < 120) * 100,
                      "by close": (e[col] < close) * 100})
    if by is None:
        return f.agg({"n": "sum", **{c: "mean" for c in f.columns if c != "n"}})
    g = f.groupby(by, observed=True)
    return g.agg({"n": "sum", **{c: "mean" for c in f.columns if c != "n"}})


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    for sym in sys.argv[1:] or ["nq", "es", "gc"]:
        e = run(sym)
        print(f"\n===== {sym}: {len(e)} sessions {e.sess.min().date()} -> {e.sess.max().date()}")
        recent = e[e.sess >= "2025-12-11"]
        side = e.side.map({1: "above", -1: "below", 0: "at"})
        print("-- last 12 months (from 2025-12-11), RTH VWAP"); print(rates(recent, "t_vwap", side[recent.index]).round(1))
        print(rates(recent, "t_vwap").round(1).to_frame("all").T)
        print("-- full sample, RTH VWAP by side"); print(rates(e, "t_vwap", side).round(1))
        for col in ["t_vwap", "t_vwap_prev", "t_frozen", "t_mirror", "t_donor", "t_donor_dyn", "t_svwap"]:
            print(col, rates(e, col).round(1).to_dict())
        e["d_or"] = e.d_pts / e.orw
        b = pd.cut(e.d_or, [-.001, .1, .2, .3, .5, .75, 10], labels=["<0.1", "0.1-0.2", "0.2-0.3", "0.3-0.5", "0.5-0.75", ">0.75"])
        print("-- donor (dynamic VWAP) by side"); print(rates(e, "t_donor_dyn", side).round(1))
        for col in ["t_vwap", "t_donor_dyn", "t_frozen", "t_mirror"]:
            print(f"-- {col} by distance at 10:00 (x opening-range width)"); print(rates(e, col, b).round(1))
        print("-- by year (RTH VWAP)"); print(rates(e, "t_vwap", e.sess.dt.year).round(1).T.to_string())
        print("-- distance at 10:00 (pts) median / p90:", e.d_pts.median().round(1), e.d_pts.quantile(.9).round(1),
              "| in OR widths:", e.d_or.median().round(2), "| median excursion away before retest (pts):", e.exc_pts.median().round(1),
              "p75", e.exc_pts.quantile(.75).round(1), "| median minutes to retest:", e.t_vwap.median())
