"""
Value-area re-entry study ("open outside the prior value area, close back inside, then traverse it").

For every range of a type (1h, 4h, Asia, London, RTH, full day, week) on NQ / ES / GC (15-year 1-minute data):
    prior profile   the PREVIOUS range of the same type: volume profile from 1-minute bars (each bar's volume spread
                    evenly over every tick from its low to its high), POC = busiest tick, value area = 70% of volume
                    grown from the POC one tick at a time toward the busier side (as research/stats/value_area.py).
                    Second profile kind "range": prior high / low, mid instead of POC (no volume).
    open            first 1-minute open of the current range; above VAH / below VAL / inside.
    trigger         for opens outside: the first clock-aligned trigger-bar close inside [VAL, VAH] before the range
                    ends ("1 close"); variant "2 closes" = two trigger-bar closes inside in a row (trigger = the second).
                    Trigger bars, scaled to the range: 1h -> 5m; 4h -> 15m; Asia / London / RTH / day -> 5m and 30m;
                    week -> 1h and 4h. Bars are aligned to 18:00 ET like every other study here.
    outcomes        from the bar after the trigger to the range's end:
        far         trades to the far edge (opened above -> VAL, opened below -> VAH)
        poc         trades to the POC (mid for "range")
        reexit      a trigger-bar close back outside on the OPEN side before the far edge is reached
        t_far       minutes from the trigger to the far edge
        mae         furthest move back toward the open side before the far edge (or the end), in VA widths
        mfe_far     furthest move beyond the far edge after reaching it, in VA widths
        rw_far / rw_poc   random-walk benchmark on the real path from the trigger: 0.5 x [moved that far up] +
                    0.5 x [moved that far down] - same distance, same time left, same volatility, direction removed.
    no-trigger rows (variant "open"): the same far / POC / random-walk measures from the open, for every outside
    open, so the effect of the trigger can be read against doing nothing.

Daily variants: "rth" = RTH open vs prior RTH profile, to the RTH close; "day" = 18:00 open vs prior full-session
profile, to 17:00; "rth_dayva" = RTH open vs prior full-session profile, to the RTH close.
RTH: NQ / ES 09:30-16:00, GC 08:20-13:30 (ET).

Excluded: partial sessions (< 1,000 bars), ranges with under half their bars, and any pair of ranges with a
contract roll between (or inside) them - raw front-month prices (research/pivots/core.py roll sessions).

Output: research/output/value_area/events_<sym>.parquet (prices, not committed).
Run from the repo root:  python3 research/value_area/build.py [nq es gc]
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.pivots.core import Market  # noqa: E402

OUT = ROOT / "research" / "output" / "value_area"
OUT.mkdir(parents=True, exist_ok=True)
TICK = {"nq": 0.25, "es": 0.25, "gc": 0.1}
RTH = {"nq": (570, 960), "es": (570, 960), "gc": (500, 810)}      # minute of day [start, end)
TRIGGERS = {"1h": (5,), "4h": (15,), "asia": (5, 30), "london": (5, 30), "rth": (5, 30), "day": (5, 30),
            "rth_dayva": (5, 30), "week": (60, 240)}


# ------------------------------------------------------------------------------------------------ kernels
@njit(cache=True)
def value_area(lo, hi, vol, tick):
    lo_t = np.empty(len(lo), np.int64)
    hi_t = np.empty(len(lo), np.int64)
    for i in range(len(lo)):
        lo_t[i] = int(round(lo[i] / tick))
        hi_t[i] = int(round(hi[i] / tick))
    base = lo_t.min()
    n = hi_t.max() - base + 1
    diff = np.zeros(n + 1)
    for i in range(len(lo)):
        per = vol[i] / (hi_t[i] - lo_t[i] + 1)
        diff[lo_t[i] - base] += per
        diff[hi_t[i] - base + 1] -= per
    prof = np.cumsum(diff)[:n]
    tot = prof.sum()
    if tot <= 0:
        return np.nan, np.nan, np.nan
    poc = int(np.argmax(prof))
    a = poc
    b = poc
    acc = prof[poc]
    while acc < 0.7 * tot:
        up = prof[b + 1] if b + 1 < n else -1.0
        dn = prof[a - 1] if a - 1 >= 0 else -1.0
        if up < 0 and dn < 0:
            break
        if up >= dn:
            b += 1
            acc += up
        else:
            a -= 1
            acc += dn
    return (base + a) * tick, (base + b) * tick, (base + poc) * tick


@njit(cache=True)
def run(o, h, l, c, v, el, ps, pe, cs, ce, tick, tf, need, kind):
    """kind 0 = volume value area, 1 = prior high / low. need = closes in a row for the trigger (0 = no trigger:
    measure from the open). Returns a 2-D float array, one row per range (see COLS)."""
    n = len(ps)
    out = np.full((n, len(COLS_T)), np.nan)
    for k in range(n):
        a0, a1, b0, b1 = ps[k], pe[k], cs[k], ce[k]
        if kind == 0:
            val, vah, poc = value_area(l[a0:a1], h[a0:a1], v[a0:a1], tick)
        else:
            vah = h[a0:a1].max()
            val = l[a0:a1].min()
            poc = 0.5 * (vah + val)
        if not (vah > val):
            continue
        w = vah - val
        op = o[b0]
        side = 1 if op > vah else (-1 if op < val else 0)        # +1 opened above, -1 opened below
        out[k, 0] = val
        out[k, 1] = vah
        out[k, 2] = poc
        out[k, 3] = side
        if side == 0:
            continue
        # ---- trigger ------------------------------------------------------------------------------------------
        start = b0                                   # first 1m bar of the measured path
        trig_px = op
        trig_i = -1
        if need > 0:
            run_ = 0
            i = b0
            while i < b1:
                # bucket end: last 1m bar of this clock bucket inside the range
                bk = el[i] // tf
                j = i
                while j + 1 < b1 and el[j + 1] // tf == bk:
                    j += 1
                cl = c[j]
                if val <= cl <= vah:
                    run_ += 1
                    if run_ >= need:
                        trig_i = j
                        break
                else:
                    run_ = 0
                i = j + 1
            if trig_i < 0:
                out[k, 4] = 0
                continue
            out[k, 4] = 1
            out[k, 5] = trig_i - b0 + 1                  # bars from the open to the trigger close (~minutes)
            start = trig_i + 1
            trig_px = c[trig_i]
            if start >= b1:
                continue
        else:
            out[k, 4] = 1
            out[k, 5] = 0
        far_px = val if side == 1 else vah
        near_px = vah if side == 1 else val
        # ---- path from start ------------------------------------------------------------------------------------
        far_t = -1
        poc_hit = 0
        adverse = 0.0
        reexit = 0
        mfe_far = 0.0
        hi_all = trig_px
        lo_all = trig_px
        i = start
        while i < b1:
            hi_all = max(hi_all, h[i])
            lo_all = min(lo_all, l[i])
            if far_t < 0:
                adv = (h[i] - trig_px) if side == 1 else (trig_px - l[i])
                adverse = max(adverse, adv)
                if (side == 1 and l[i] <= far_px) or (side == -1 and h[i] >= far_px):
                    far_t = i
                elif reexit == 0 and need > 0:
                    # trigger-bar close back outside on the open side
                    last = (i + 1 == b1) or (el[i + 1] // tf != el[i] // tf)
                    if last and ((side == 1 and c[i] > near_px) or (side == -1 and c[i] < near_px)):
                        reexit = 1
            else:
                ext = (far_px - l[i]) if side == 1 else (h[i] - far_px)
                mfe_far = max(mfe_far, ext)
            if (side == 1 and l[i] <= poc) or (side == -1 and h[i] >= poc):
                poc_hit = 1
            i += 1
        d_far = (trig_px - far_px) * side
        d_poc = (trig_px - poc) * side
        up = hi_all - trig_px
        dn = trig_px - lo_all
        out[k, 6] = 1.0 if far_t >= 0 else 0.0
        out[k, 7] = far_t - start + 1 if far_t >= 0 else np.nan
        out[k, 8] = poc_hit
        out[k, 9] = reexit
        out[k, 10] = adverse / w
        out[k, 11] = mfe_far / w if far_t >= 0 else np.nan
        out[k, 12] = 0.5 * (up >= d_far) + 0.5 * (dn >= d_far) if d_far > 0 else 1.0
        out[k, 13] = 0.5 * (up >= d_poc) + 0.5 * (dn >= d_poc) if d_poc > 0 else 1.0
        out[k, 14] = d_far / w
        out[k, 15] = trig_px
    return out


COLS = ["val", "vah", "poc", "side", "trig", "t_trig", "far", "t_far", "poc_hit", "reexit", "mae", "mfe_far",
        "rw_far", "rw_poc", "d_far", "trig_px"]
COLS_T = tuple(range(len(COLS)))


# ------------------------------------------------------------------------------------------------ ranges
def ranges(m, sym):
    """All ranges: DataFrame(rtype, slot, sess, s, e) with s / e row bounds in the 1-minute arrays."""
    el = m.bar_el.astype(np.int64)
    day = m.day
    r0, r1 = ((x - 1080) % 1440 for x in RTH[sym])
    rows = []
    for sess, st, en in zip(day.index, day.start.to_numpy(), day.end.to_numpy()):
        e = el[st:en]
        rows.append(("day", 0, sess, st, en, 1380))

        def add(rt, slot, lo, hi, full):
            k0 = np.searchsorted(e, lo, side="left")
            k1 = np.searchsorted(e, hi, side="left")
            if k1 > k0:
                rows.append((rt, slot, sess, st + k0, st + k1, full))
        add("asia", 0, 0, 480, 480)
        add("london", 0, 480, 840, 360)
        add("rth", 0, r0, r1, r1 - r0)
        for slot in range(23):
            add("1h", slot, slot * 60, slot * 60 + 60, 60)
        for slot in range(6):
            add("4h", slot, slot * 240, min(slot * 240 + 240, 1380), min(240, 1380 - slot * 240))
    for wk, st, en, ok in zip(m.week.index, m.week.start.to_numpy(), m.week.end.to_numpy(), m.week.ok.to_numpy()):
        rows.append(("week", 0, wk, st, en, 5 * 1380))
    R = pd.DataFrame(rows, columns=["rtype", "slot", "sess", "s", "e", "full"])
    R["nb"] = R.e - R.s
    return R


def pairs(m, R, sym):
    """Current range + the previous range of the same type, with usability flags."""
    day = m.day
    rolls = np.sort(np.asarray(m.rolls.values, dtype="datetime64[ns]"))
    bad_day = set(day.index[day.n < 1000])
    out = []
    for rt in ("1h", "4h", "asia", "london", "rth", "day", "week"):
        cur = R[R.rtype == rt].sort_values("s").reset_index(drop=True)
        prv = cur.shift(1)
        x = cur.copy()
        x["ps"], x["pe"], x["psess"], x["pnb"] = prv.s, prv.e, prv.sess, prv.nb
        out.append(x)
    # RTH open vs the prior FULL-session profile
    rth = R[R.rtype == "rth"].set_index("sess")
    dd = R[R.rtype == "day"].set_index("sess")
    sess_sorted = dd.index.sort_values()
    prev = pd.Series(sess_sorted[:-1], index=sess_sorted[1:])
    x = rth.reset_index()
    ps = prev.reindex(x.sess).to_numpy()
    x["psess"] = ps
    x["ps"] = dd.s.reindex(ps).to_numpy()
    x["pe"] = dd.e.reindex(ps).to_numpy()
    x["pnb"] = dd.nb.reindex(ps).to_numpy()
    x["rtype"] = "rth_dayva"
    out.append(x)
    P = pd.concat(out, ignore_index=True).dropna(subset=["ps"])
    P["psess"] = pd.to_datetime(P.psess)
    # usable: both ranges at least half full, neither session partial, no roll in [prior sess, current sess]
    half = (P.nb >= 0.5 * P.full) & (P.pnb >= 0.5 * np.where(P.rtype == "rth_dayva", 1380, P.full))
    partial = P.sess.isin(bad_day) | P.psess.isin(bad_day)
    if P.rtype.eq("week").any():
        wk_ok = m.week.ok
        partial |= (P.rtype == "week") & ~P.sess.map(wk_ok).fillna(False).astype(bool)
    lo = np.searchsorted(rolls, P.psess.to_numpy(), side="left")
    hi = np.searchsorted(rolls, P.sess.to_numpy(), side="right")
    roll = hi > lo
    if True:   # a week spans a roll if any of its sessions is a roll session
        wk = P.rtype == "week"
        wend = P.sess + pd.Timedelta(days=6)
        hi_w = np.searchsorted(rolls, wend.to_numpy(), side="right")
        roll = np.where(wk, hi_w > lo, roll)
    P["ok"] = half & ~partial & ~roll
    gap = (P.sess - P.psess).dt.days
    P.loc[(P.rtype != "week") & (gap > 4), "ok"] = False          # prior range more than a long weekend back
    return P[P.ok].reset_index(drop=True)


def build(sym):
    t0 = time.time()
    m = Market(sym)
    from research.scripts.build_15y import load_15y
    d = load_15y(sym).sort_values("ts").reset_index(drop=True)
    vol = d.volume.to_numpy(np.float64)
    assert len(vol) == len(m.o)
    R = ranges(m, sym)
    P = pairs(m, R, sym)
    el = m.bar_el.astype(np.int64)
    parts = []
    for rt, g in P.groupby("rtype", sort=False):
        args = [g[k].to_numpy(np.int64) for k in ("ps", "pe", "s", "e")]
        rng = np.array([m.h[a:b].max() - m.l[a:b].min() for a, b in zip(g.s.to_numpy(), g.e.to_numpy())])
        for kind, kname in ((0, "va"), (1, "range")):
            variants = [("open", 1, 0)] + [(f"{tf}m x{need}", tf, need) for tf in TRIGGERS[rt] for need in (1, 2)]
            for vname, tf, need in variants:
                res = run(m.o, m.h, m.l, m.c, vol, el, *args, TICK[sym], tf, need, kind)
                df = pd.DataFrame(res, columns=COLS)
                df["rtype"], df["slot"], df["sess"], df["profile"], df["variant"] = rt, g.slot.to_numpy(), g.sess.to_numpy(), kname, vname
                df["open_px"] = m.o[g.s.to_numpy()]
                df["dur"] = g.nb.to_numpy()
                df["rng"] = rng                                     # this range's own high - low
                parts.append(df)
    E = pd.concat(parts, ignore_index=True)
    E["sym"] = sym
    E.to_parquet(OUT / f"events_{sym}.parquet", index=False)
    print(f"{sym}: {len(P):,} range pairs, {len(E):,} rows, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["nq", "es", "gc"]):
        build(s)
