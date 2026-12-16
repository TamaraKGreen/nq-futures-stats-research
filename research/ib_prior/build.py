"""
Prior-range study: one row per range, describing where it opened against the PRIOR range, how it traded against that
prior range, and (for opening-hour ranges) how its own high / low were broken afterwards. Purely descriptive: counts,
percentages, times and distances.

Range types (NY time; 'prior' in brackets; value area = 70% volume profile of the prior range unless noted)
  rth_ib       first RTH hour, NQ / ES 09:30-10:30, GC 08:20-09:20   [previous day's RTH IB; VA = previous RTH]
  london_ib    02:00-03:00                                           [previous day's; VA = previous London session]
  asia_ib      18:00-19:00                                           [previous day's; VA = previous Asia session]
  asia         18:00-02:00                                           [previous day's Asia]
  london       02:00-08:00                                           [previous day's London]
  rth          NQ / ES 09:30-16:00, GC 08:20-13:30                   [previous day's RTH]
  day          18:00-17:00 futures day                               [previous day]
  4h           six 4h bars from 18:00 (slot 0 18:00, 1 22:00, 2 02:00, 3 06:00, 4 10:00, 5 14:00-17:00)
                                                                     [the 4h bar before it]
  1h, 30m      23 hourly / 46 half-hourly bars from 18:00 (slot 0 = 18:00)  [the bar before it; slot 0 vs the
                                                                     previous day's last bar, 16:00 / 16:30]
  london_asia  London session                                        [same night's Asia session]
  rth_on       RTH                                                   [same day's overnight, 18:00 to the RTH open]

Clean data only: no partial day, no contract roll inside the pair (research/pivots/core.py), prior-day pairs must be
consecutive futures days, every range at least half filled (IBs 30 of 60 one-minute bars; a missing minute = no trade).

Per row
  open_loc     open vs prior range: above / inside upper / inside lower / below
  rel          range vs prior: above (no overlap) / higher / inside / outside / lower / below (no overlap)
  r_va, open_va  range / open vs the prior value area
  atr_reg, vix_band, width   volatility filters (14-day ATR % ranked over 250 days; prior VIX close; range width vs
               the median of the previous 20 of the same type and slot)
  within the range: high_first, minutes to high / low, took prior high / low (one tick through), which first, minutes
               to it, back inside the prior range (for outside opens), close vs prior range, close in own range half
  after the range (opening-hour types only, to the end of their session): first break of the range, both sides,
               break times, after the first break: depth back into the range (25% / midpoint), extension in
               range widths, close vs range, prior high / low traded

Output: research/output/ib_prior/rows_<sym>.parquet (prices, not committed).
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
BIG = 10 ** 9


def first_idx(mask):
    k = np.flatnonzero(mask)
    return int(k[0]) if len(k) else BIG


def windows(m, sym):
    """{sess: {name: (s, e)}} row bounds of every window that is at least half filled."""
    el = m.bar_el.astype(np.int64)
    r0, r1 = ((x - 1080) % 1440 for x in RTH[sym])
    spec = {"asia_ib": (0, 60), "london_ib": (480, 540), "rth_ib": (r0, r0 + 60),
            "asia": (0, 480), "london": (480, 840), "rth": (r0, r1), "day": (0, 1380), "on": (0, r0),
            "asia_rest": (60, 480), "london_rest": (540, 840), "rth_rest": (r0 + 60, r1)}
    for k in range(6):
        spec[f"4h{k}"] = (240 * k, min(240 * k + 240, 1380))
    for k in range(23):
        spec[f"1h{k}"] = (60 * k, 60 * k + 60)
    for k in range(46):
        spec[f"30m{k}"] = (30 * k, 30 * k + 30)
    W = {}
    for sess, st, en, n in zip(m.day.index, m.day.start.to_numpy(), m.day.end.to_numpy(), m.day.n.to_numpy()):
        if n < 1000:
            continue
        e = el[st:en]
        d = {}
        for name, (a, b) in spec.items():
            k0, k1 = np.searchsorted(e, a), np.searchsorted(e, b)
            need = 30 if name.endswith("_ib") else 0.5 * (b - a)
            if k1 - k0 >= need:
                d[name] = (st + k0, st + k1)
        W[sess] = d
    return W


# (type, slot, current window, prior window, prior is previous day?, (VA window, previous day?), after window)
def pairs_spec():
    P = [("rth_ib", 0, "rth_ib", "rth_ib", True, ("rth", True), "rth_rest"),
         ("london_ib", 0, "london_ib", "london_ib", True, ("london", True), "london_rest"),
         ("asia_ib", 0, "asia_ib", "asia_ib", True, ("asia", True), "asia_rest"),
         ("asia", 0, "asia", "asia", True, ("asia", True), None),
         ("london", 0, "london", "london", True, ("london", True), None),
         ("rth", 0, "rth", "rth", True, ("rth", True), None),
         ("day", 0, "day", "day", True, ("day", True), None),
         ("london_asia", 0, "london", "asia", False, ("asia", False), None),
         ("rth_on", 0, "rth", "on", False, ("on", False), None),
         ("4h", 0, "4h0", "4h5", True, ("4h5", True), None)]
    for k in range(1, 6):
        P.append(("4h", k, f"4h{k}", f"4h{k - 1}", False, (f"4h{k - 1}", False), None))
    for tf, nb in (("1h", 23), ("30m", 46)):
        P.append((tf, 0, f"{tf}0", f"{tf}{nb - 1}", True, (f"{tf}{nb - 1}", True), None))
        for k in range(1, nb):
            P.append((tf, k, f"{tf}{k}", f"{tf}{k - 1}", False, (f"{tf}{k - 1}", False), None))
    return P


def build(sym):
    t0 = time.time()
    m = Market(sym)
    d = load_15y(sym).sort_values("ts").reset_index(drop=True)
    vol = d.volume.to_numpy(np.float64)
    tick = TICK[sym]
    o, h, l, c = m.o, m.h, m.l, m.c
    el = m.bar_el.astype(np.int64)
    W = windows(m, sym)
    day = m.day
    sessions = list(day.index)
    prev_of = {sessions[i]: sessions[i - 1] for i in range(1, len(sessions))}
    ok = day.ok
    nmap = day.n
    va_cache = {}

    def va(s, e):
        if (s, e) not in va_cache:
            va_cache[(s, e)] = value_area(l[s:e], h[s:e], vol[s:e], tick)
        return va_cache[(s, e)]

    rows = []
    for rtype, slot, cur, pri, pday, (vaw, vaday), aft in pairs_spec():
        for sess, wd in W.items():
            if not ok.get(sess, False) or cur not in wd:
                continue
            ps = prev_of.get(sess)
            if pday:
                if ps is None or nmap[ps] < 1000 or ps not in W:
                    continue
                pw = W[ps]
            else:
                pw = wd
            if pri not in pw:
                continue
            vw = W[ps] if vaday else wd
            if vaw not in vw:
                continue
            A = wd.get(aft) if aft else None
            if aft and A is None:
                continue
            r = one(o, h, l, c, el, tick, wd[cur], pw[pri], vw[vaw], A, va)
            if r is None:
                continue
            r.update(rtype=rtype, slot=slot, sess=sess, psess=ps if pday else sess)
            rows.append(r)
    X = pd.DataFrame(rows)
    add_regimes(X, m)
    X["sym"] = sym
    X.to_parquet(OUT / f"rows_{sym}.parquet", index=False)
    print(f"{sym}: {len(X):,} rows, {time.time() - t0:.0f}s", flush=True)
    print(X.groupby(["rtype", "slot"]).size().to_string(), flush=True)


def one(o, h, l, c, el, tick, U, P, V, A, va):
    s, e = U
    pH, pL = h[P[0]:P[1]].max(), l[P[0]:P[1]].min()
    val, vah, poc = va(*V)
    hi, lo = h[s:e], l[s:e]
    H, L = hi.max(), lo.min()
    w = H - L
    if not (w > 0 and pH > pL and vah > val):
        return None
    th, tl = int(np.argmax(hi)), int(np.argmin(lo))
    base = el[s]
    op, cl = o[s], c[e - 1]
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
        rva = "above VA"
    elif H < val:
        rva = "below VA"
    elif L >= val and H <= vah:
        rva = "inside VA"
    elif L < val and H > vah:
        rva = "engulfs VA"
    elif H > vah:
        rva = "overlaps VAH"
    else:
        rva = "overlaps VAL"
    open_va = "above VA" if op > vah else "below VA" if op < val else "inside VA"
    # taking the prior range's high / low inside the current range
    tu, td = first_idx(hi >= pH + tick), first_idx(lo <= pL - tick)
    if tu == BIG and td == BIG:
        ft = "neither"
    elif tu == td:
        ft = "same bar"
    else:
        ft = "high" if tu < td else "low"
    if open_loc == "above":
        back = float((lo <= pH).any())
    elif open_loc == "below":
        back = float((hi >= pL).any())
    else:
        back = np.nan
    r = dict(open=op, pH=pH, pL=pL, val=val, vah=vah, H=H, L=L, w=w, pw=pH - pL,
             open_loc=open_loc, rel=rel, r_va=rva, open_va=open_va,
             high_first=np.nan if th == tl else float(th < tl),
             t_high=float(el[s + th] - base), t_low=float(el[s + tl] - base),
             took_pH=float(tu < BIG), took_pL=float(td < BIG), took_first=ft,
             t_took=float(el[s + min(tu, td)] - base) if min(tu, td) < BIG else np.nan,
             back_inside=back,
             close_vs_prior="above" if cl > pH else "below" if cl < pL else "inside",
             close_upper=float(cl >= L + 0.5 * w), open_pos=(op - pL) / (pH - pL),
             w_ratio=w / (pH - pL))
    if A is None:
        return r
    a0, a1 = A
    rh, rl, rc = h[a0:a1], l[a0:a1], c[a1 - 1]
    up_t, dn_t = first_idx(rh >= H + tick), first_idx(rl <= L - tick)
    if up_t == BIG and dn_t == BIG:
        fb = "none"
    elif up_t == dn_t:
        fb = "same bar"
    else:
        fb = "up" if up_t < dn_t else "down"
    ab = el[a0]
    r.update(first_break=fb, broke_up=float(up_t < BIG), broke_dn=float(dn_t < BIG),
             both=float(up_t < BIG and dn_t < BIG),
             t_up=float(el[a0 + up_t] - ab) if up_t < BIG else np.nan,
             t_dn=float(el[a0 + dn_t] - ab) if dn_t < BIG else np.nan,
             ext_up=max(rh.max() - H, 0) / w, ext_dn=max(L - rl.min(), 0) / w,
             close_vs_range="above" if rc > H else "below" if rc < L else "inside",
             tag_pH_after=float((rh >= pH).any()), tag_pL_after=float((rl <= pL).any()))
    # after the FIRST break, from the next bar on: how far back into the range (in range widths; 0.5 = midpoint,
    # 1 = the opposite side) and how far it ran beyond the break side
    if fb == "up" and up_t + 1 < len(rh):
        d_ = max(H - rl[up_t + 1:].min(), 0) / w
        r.update(fb_depth=d_, fb_q=float(d_ >= 0.25), fb_mid=float(d_ >= 0.5), fb_ext=(rh[up_t:].max() - H) / w)
    elif fb == "down" and dn_t + 1 < len(rl):
        d_ = max(rh[dn_t + 1:].max() - L, 0) / w
        r.update(fb_depth=d_, fb_q=float(d_ >= 0.25), fb_mid=float(d_ >= 0.5), fb_ext=(L - rl[dn_t:].min()) / w)
    return r


def add_regimes(X, m):
    day = m.day
    rng_pct = ((day.H - day.L) / day.C * 100)
    atr = rng_pct.rolling(14, min_periods=14).mean().shift(1)                 # known before the day starts
    rank = atr.rolling(250, min_periods=120).apply(lambda s: (s[:-1] < s[-1]).mean(), raw=True)
    r = rank.reindex(X.sess).to_numpy()
    X["atr_reg"] = np.select([r < 1 / 3, r < 2 / 3, r >= 2 / 3], ["low", "mid", "high"], default="")
    v = pd.read_csv(VIX, parse_dates=["date"]).set_index("date").close
    prior = v.reindex(pd.date_range(v.index.min(), X.sess.max())).ffill().shift(1)   # last close before the day
    vx = prior.reindex(X.sess).to_numpy().copy()
    vx[X.sess.to_numpy() > np.datetime64(v.index.max() + pd.Timedelta(days=1))] = np.nan
    X["vix_band"] = pd.cut(pd.Series(vx), [0, 15, 20, 30, 999], right=False,
                           labels=["<15", "15-20", "20-30", ">=30"]).astype(str).to_numpy()
    X.sort_values(["rtype", "slot", "sess"], inplace=True)
    med = X.groupby(["rtype", "slot"]).w.transform(lambda s: s.rolling(20, min_periods=10).median().shift(1))
    q = X.w / med
    X["width"] = np.select([q < 0.75, q < 1.25, q >= 1.25], ["narrow <0.75x", "normal", "wide >=1.25x"], default="")
    X.reset_index(drop=True, inplace=True)


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["nq", "es", "gc"]):
        build(s)
