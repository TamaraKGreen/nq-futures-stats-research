"""
Prior-IB study: one row per RTH day with where today opened relative to YESTERDAY's initial balance, how today's
IB sits against the prior IB and the prior value area, the volatility regime, and today's IB outcomes.

IB          first RTH hour: NQ / ES 09:30-10:30, GC 08:20-09:20 (ET). Rest of day = IB end to the RTH close
            (NQ / ES 16:00, GC 13:30).
Prior IB    the previous day's IB (both days clean: no partial session, no contract roll between them -
            research/pivots/core.py).
Open        first IB bar's open: above the prior IB / inside (upper or lower half) / below.
Relation    today's IB vs the prior IB, known at IB end: above (no overlap), higher (higher high and higher low),
            inside, outside, lower, below (no overlap).
Value area  prior day's RTH value area (70%, from 1-minute volume, as research/value_area/build.py). Today's IB:
            inside VA / overlaps VAH / overlaps VAL / engulfs VA / above VA / below VA. Open: above / inside / below.
Regimes     atr_reg: 14-day mean futures-day range (% of price), ranked against the trailing 250 days: low / mid /
            high thirds. vix: prior VIX close (<15, 15-20, 20-30, >=30). ib_w: IB width vs the median of the
            previous 20 IBs (<0.75x, normal, >=1.25x).
Outcomes    high_first  IB high printed before the IB low (same bar = unknown)
            first break after the IB: up / down / none (a bar breaking both sides at once = unknown)
            broke_up, broke_dn, both; close above IB / inside / below; extension beyond each side in IB widths;
            tags of the prior IB high / low after the IB
            rw_*        random walk from the IB close: the real rest-of-day path with its direction removed (half
                        as is, half mirrored), same distances to IBH / IBL, same time and volatility.

Output: research/output/ib_prior/days_<sym>.parquet (prices, not committed).
Run from the repo root: python3 research/ib_prior/build.py [nq es gc]
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.pivots.core import Market                       # noqa: E402
from research.scripts.build_15y import load_15y               # noqa: E402
from research.value_area.build import value_area              # noqa: E402

OUT = ROOT / "research" / "output" / "ib_prior"
OUT.mkdir(parents=True, exist_ok=True)
TICK = {"nq": 0.25, "es": 0.25, "gc": 0.1}
RTH = {"nq": (570, 960), "es": (570, 960), "gc": (500, 810)}
VIX = ROOT / "research" / "volatility" / "data" / "vol_indexes" / "VIX.csv"


def first_idx(mask):
    k = np.flatnonzero(mask)
    return k[0] if len(k) else 10 ** 9


def build(sym):
    t0 = time.time()
    m = Market(sym)
    d = load_15y(sym).sort_values("ts").reset_index(drop=True)
    vol = d.volume.to_numpy(np.float64)
    tick = TICK[sym]
    a, b = RTH[sym]
    day = m.day
    rows = []
    for sess, st, en, n in zip(day.index, day.start.to_numpy(), day.end.to_numpy(), day.n.to_numpy()):
        if n < 1000:
            continue
        mm = m.mins[st:en]
        ib = np.flatnonzero((mm >= a) & (mm < a + 60)) + st
        rest = np.flatnonzero((mm >= a + 60) & (mm < b)) + st
        rth = np.flatnonzero((mm >= a) & (mm < b)) + st
        if len(ib) < 50 or len(rest) < 0.8 * (b - a - 60):
            continue
        rows.append((sess, ib[0], ib[-1] + 1, rest[0], rest[-1] + 1, rth[0], rth[-1] + 1))
    D = pd.DataFrame(rows, columns=["sess", "i0", "i1", "r0", "r1", "t0", "t1"])
    o, h, l, c = m.o, m.h, m.l, m.c
    out = []
    for k in range(1, len(D)):
        p, q = D.iloc[k - 1], D.iloc[k]
        out.append(day_row(sym, tick, o, h, l, c, vol, p, q))
    X = pd.DataFrame([r for r in out if r is not None])
    # clean pairs only: today's day table row must be ok (no roll today / yesterday, no partial yesterday) and the
    # prior RTH day must be the previous futures day (no holiday gap)
    ok = day.ok.reindex(X.sess).to_numpy()
    prev_sess = pd.Series(day.index[:-1], index=day.index[1:])
    X = X[ok & (X.psess == prev_sess.reindex(X.sess).to_numpy())].reset_index(drop=True)
    add_regimes(X, m)
    X["sym"] = sym
    X.to_parquet(OUT / f"days_{sym}.parquet", index=False)
    print(f"{sym}: {len(X):,} days, {time.time() - t0:.0f}s", flush=True)


def day_row(sym, tick, o, h, l, c, vol, p, q):
    # prior day: IB and RTH value area
    pH, pL = h[p.i0:p.i1].max(), l[p.i0:p.i1].min()
    val, vah, poc = value_area(l[p.t0:p.t1], h[p.t0:p.t1], vol[p.t0:p.t1], tick)
    # today's IB
    hi, lo = h[q.i0:q.i1], l[q.i0:q.i1]
    H, L = hi.max(), lo.min()
    w = H - L
    if not (w > 0 and pH > pL and vah > val):
        return None
    th, tl = int(np.argmax(hi)), int(np.argmin(lo))
    op = o[q.i0]
    pm = 0.5 * (pH + pL)
    open_loc = "above" if op > pH else "below" if op < pL else ("inside upper" if op >= pm else "inside lower")
    if L > pH:
        rel = "above (no overlap)"
    elif H < pL:
        rel = "below (no overlap)"
    elif H > pH and L < pL:
        rel = "outside"
    elif H <= pH and L >= pL:
        rel = "inside"
    elif H > pH:
        rel = "higher"
    else:
        rel = "lower"
    if L > vah:
        ibva = "above VA"
    elif H < val:
        ibva = "below VA"
    elif L >= val and H <= vah:
        ibva = "inside VA"
    elif L < val and H > vah:
        ibva = "engulfs VA"
    elif H > vah:
        ibva = "overlaps VAH"
    else:
        ibva = "overlaps VAL"
    open_va = "above VA" if op > vah else "below VA" if op < val else "inside VA"
    # rest of the day
    rh, rl, rc = h[q.r0:q.r1], l[q.r0:q.r1], c[q.r1 - 1]
    up_t = first_idx(rh >= H + tick)
    dn_t = first_idx(rl <= L - tick)
    p0 = c[q.i1 - 1]
    du, dl = H + tick - p0, p0 - (L - tick)
    m_up_t = first_idx(rl <= p0 - du)               # mirrored path breaks up when the real path falls du
    m_dn_t = first_idx(rh >= p0 + dl)
    big = 10 ** 9

    def first_side(u, dn):
        if u == big and dn == big:
            return "none"
        if u == dn:
            return "same bar"
        return "up" if u < dn else "down"
    fs, mfs = first_side(up_t, dn_t), first_side(m_up_t, m_dn_t)
    return dict(
        sess=q.sess, psess=p.sess, open=op, pH=pH, pL=pL, val=val, vah=vah, poc=poc, H=H, L=L, w=w,
        open_loc=open_loc, rel=rel, ib_va=ibva, open_va=open_va,
        high_first=np.nan if th == tl else float(th < tl), t_high=th, t_low=tl,
        first=fs, rw_first=mfs, broke_up=float(up_t < big), broke_dn=float(dn_t < big),
        both=float(up_t < big and dn_t < big), rw_up=0.5 * (up_t < big) + 0.5 * (m_up_t < big),
        rw_dn=0.5 * (dn_t < big) + 0.5 * (m_dn_t < big),
        rw_both=0.5 * (up_t < big and dn_t < big) + 0.5 * (m_up_t < big and m_dn_t < big),
        close_loc="above IB" if rc > H else "below IB" if rc < L else "inside IB",
        ext_up=max(rh.max() - H, 0) / w, ext_dn=max(L - rl.min(), 0) / w,
        tag_pH=float((rh >= pH).any()), tag_pL=float((rl <= pL).any()),
        open_pos=(op - pL) / (pH - pL), p0_pos=(p0 - L) / w)


def add_regimes(X, m):
    day = m.day
    rng_pct = ((day.H - day.L) / day.C * 100)
    atr = rng_pct.rolling(14, min_periods=14).mean().shift(1)                 # known before the day starts
    rank = atr.rolling(250, min_periods=120).apply(lambda s: (s[:-1] < s[-1]).mean() if len(s) > 1 else np.nan, raw=True)
    X["atr_pct"] = atr.reindex(X.sess).to_numpy()
    r = rank.reindex(X.sess).to_numpy()
    X["atr_reg"] = np.select([r < 1 / 3, r < 2 / 3, r >= 2 / 3], ["low", "mid", "high"], default="")
    v = pd.read_csv(VIX, parse_dates=["date"]).set_index("date").close
    prior = v.reindex(pd.date_range(v.index.min(), X.sess.max())).ffill().shift(1)   # last close before the day
    vx = prior.reindex(X.sess).to_numpy().copy()
    vx[X.sess.to_numpy() > np.datetime64(v.index.max() + pd.Timedelta(days=1))] = np.nan
    X["vix"] = vx
    X["vix_band"] = pd.cut(X.vix, [0, 15, 20, 30, 999], right=False, labels=["<15", "15-20", "20-30", ">=30"]).astype(str)
    med = X.w.rolling(20, min_periods=10).median().shift(1)
    rel = X.w / med
    X["ib_w"] = np.select([rel < 0.75, rel < 1.25, rel >= 1.25], ["narrow <0.75x", "normal", "wide >=1.25x"], default="")


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["nq", "es", "gc"]):
        build(s)
