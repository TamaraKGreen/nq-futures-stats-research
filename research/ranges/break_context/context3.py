"""
Range-close contexts, batch 2 (all known when the range closes; the baseline shares them):

  hl_order    which extreme formed first inside the range: high first / low first / same minute
  prev_sweep  this range vs the previous range of the same series (previous slot, session or day):
              swept its high and closed back inside it / swept its low and closed back inside / took both sides and
              closed inside / closed above its high / closed below its low / stayed inside it
  body        candle body (|close - open|) as a share of the width
  wick        long upper wick / long lower wick / balanced (long = at least 2x the other wick and >= 25% of width)
  vol_poc     third of the range with the most 1-minute volume (volume placed at each minute's close)
  news        FOMC day / NFP day / both / neither (econ_calendar.csv; CPI dates are not available yet)
  news_time   on FOMC / NFP days: release before the range started / inside the range / after the range closed
  orb_ib      IB only: what the opening range (first 30 RTH minutes) had done by the time the IB closed -
              broke up only / broke down only / broke both / no break
"""
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ROOT = Path(__file__).resolve().parents[3]
CAL = ROOT / "research" / "data" / "econ_calendar.csv"
CTX3 = ["hl_order", "prev_sweep", "body", "wick", "vol_poc", "news", "news_time", "orb_ib"]
ORDER3 = {
    "hl_order": ["high first", "same minute", "low first"],
    "prev_sweep": ["closed below prev low", "swept prev low, closed inside", "inside prev range",
                   "took both, closed inside", "swept prev high, closed inside", "closed above prev high"],
    "body": ["< 25% of width", "25-50%", "50-75%", ">= 75%"],
    "wick": ["long lower wick", "balanced", "long upper wick"],
    "vol_poc": ["POC low third", "POC middle third", "POC high third"],
    "news": ["FOMC day", "NFP day", "FOMC and NFP", "no FOMC / NFP"],
    "news_time": ["release before the range", "release inside the range", "release after the range"],
    "orb_ib": ["ORB broke up only", "ORB broke down only", "ORB broke both", "ORB no break"],
}


@njit(cache=True)
def _anatomy(H, L, C, V, since, i0, i1, hi, lo, orb_end):
    n = i0.shape[0]
    jh = np.full(n, -1, np.int64)
    jl = np.full(n, -1, np.int64)
    poc = np.full(n, -1, np.int8)
    orb = np.full(n, -1, np.int8)
    for e in range(n):
        a, b = i0[e], i1[e]
        if a < 0 or b < a:
            continue
        w = hi[e] - lo[e]
        vt = np.zeros(3)
        for j in range(a, b + 1):
            if jh[e] < 0 and H[j] >= hi[e]:
                jh[e] = j
            if jl[e] < 0 and L[j] <= lo[e]:
                jl[e] = j
            if w > 0:
                k = int((C[j] - lo[e]) / w * 3)
                k = min(max(k, 0), 2)
                vt[k] += V[j]
        if w > 0 and vt.sum() > 0:
            poc[e] = np.argmax(vt)
        if orb_end[e] >= 0:                          # IB: opening range = minutes before orb_end
            oh, ol = -1e18, 1e18
            for j in range(a, b + 1):
                if since[j] < orb_end[e]:
                    oh = max(oh, H[j])
                    ol = min(ol, L[j])
            if oh > -1e18:
                up, dn = False, False
                for j in range(a, b + 1):
                    if since[j] >= orb_end[e]:
                        up = up or H[j] > oh
                        dn = dn or L[j] < ol
                orb[e] = 3 if (up and dn) else (1 if up else (2 if dn else 0))
    return jh, jl, poc, orb


def _cal():
    cal = pd.read_csv(CAL, parse_dates=["date"])
    hm = cal.time_et.str.split(":", expand=True).astype(int)
    cal["since"] = (hm[0] * 60 + hm[1] - 1080) % 1440
    return cal


def context3(w, df):
    """w: ranges (build.windows + context, same row order as the events table); df: the symbol's 1-minute bars."""
    H, L, C = (df[c].to_numpy().astype(np.float64) for c in ("high", "low", "close"))
    V = df.volume.to_numpy().astype(np.float64)
    since = df.since.to_numpy().astype(np.int64)
    tf = w.tf.astype(str).to_numpy()
    hi, lo, op, cl = (w[c].to_numpy().astype(np.float64) for c in ("high", "low", "open", "close"))
    width = hi - lo
    orb_end = np.where(tf == "ib", w.ws.to_numpy() + 30, -1).astype(np.int64)
    jh, jl, poc, orb = _anatomy(H, L, C, V, since, w.i0.to_numpy().astype(np.int64), w.i1.to_numpy().astype(np.int64),
                                hi, lo, orb_end)
    out = pd.DataFrame(index=w.index)
    ok = width > 0
    S = lambda x: pd.Series(x, index=w.index, dtype="object").where(ok).astype("string")   # noqa: E731
    out["ctx_hl_order"] = S(np.where(jh < jl, "high first", np.where(jl < jh, "low first", "same minute")))
    # previous range of the same series
    key = pd.DataFrame({"tf": tf, "sess": w.sess.to_numpy(), "slot": w.slot.to_numpy()}, index=w.index)
    order = key.sort_values(["tf", "sess", "slot"]).index
    ph = pd.Series(hi, index=w.index).loc[order].groupby(key.tf.loc[order]).shift(1).reindex(w.index).to_numpy()
    pl = pd.Series(lo, index=w.index).loc[order].groupby(key.tf.loc[order]).shift(1).reindex(w.index).to_numpy()
    th, tl = hi > ph, lo < pl
    sw = np.select([cl > ph, cl < pl, th & tl, th, tl], ["closed above prev high", "closed below prev low",
                                                         "took both, closed inside", "swept prev high, closed inside",
                                                         "swept prev low, closed inside"], "inside prev range")
    out["ctx_prev_sweep"] = S(np.where(np.isnan(ph), None, sw))
    with np.errstate(invalid="ignore", divide="ignore"):
        body = np.abs(cl - op) / width
        uw = (hi - np.maximum(op, cl)) / width
        lw = (np.minimum(op, cl) - lo) / width
    out["ctx_body"] = S(pd.cut(body, [-1e-9, .25, .5, .75, 1 + 1e-9], right=False,
                               labels=ORDER3["body"]).astype("object"))
    out["ctx_wick"] = S(np.select([(uw >= 2 * lw) & (uw >= .25), (lw >= 2 * uw) & (lw >= .25)],
                                  ["long upper wick", "long lower wick"], "balanced"))
    out["ctx_vol_poc"] = S(np.where(poc >= 0, np.array(ORDER3["vol_poc"], dtype=object)[np.clip(poc, 0, 2)], None))
    # news days (the session's own date: an 08:30 release on date D belongs to session D)
    cal = _cal()
    sess = pd.to_datetime(w.sess.to_numpy()).normalize()
    fomc = cal[cal.event == "FOMC"].drop_duplicates("date").set_index("date").since
    nfp = cal[cal.event == "NFP"].drop_duplicates("date").set_index("date").since
    f_t, n_t = fomc.reindex(sess).to_numpy(), nfp.reindex(sess).to_numpy()
    isf, isn = ~np.isnan(f_t), ~np.isnan(n_t)
    out["ctx_news"] = pd.Series(np.select([isf & isn, isf, isn], ["FOMC and NFP", "FOMC day", "NFP day"], "no FOMC / NFP"),
                                index=w.index, dtype="string")
    rel = np.where(isn, n_t, f_t)                         # the (first) release time, minutes since 18:00
    ws, we = w.ws.to_numpy(), w.we.to_numpy()
    nt = np.select([rel < ws, rel < we], ["release before the range", "release inside the range"], "release after the range")
    out["ctx_news_time"] = pd.Series(np.where(isf | isn, nt, None), index=w.index, dtype="object").astype("string")
    labs = np.array(["ORB no break", "ORB broke up only", "ORB broke down only", "ORB broke both"], dtype=object)
    out["ctx_orb_ib"] = pd.Series(np.where(orb >= 0, labs[np.clip(orb, 0, 3)], None), index=w.index,
                                  dtype="object").astype("string")
    return out
