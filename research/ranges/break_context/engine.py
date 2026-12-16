"""
Break / retracement / excursion engine for time-based ranges, 15-year NQ / ES / GC 1-minute data.

A RANGE is a clock window (daily, asia, london, overnight, rth, 4h, 1h, 30m, 15m). Its levels are fixed when the
window closes; everything is measured on 1-minute bars from the first bar after it.

HORIZONS (6 checkpoints per range, measured in CME trading minutes - weekends and the 17:00 break are skipped)
  h1, h2, h4  1x / 2x / 4x the range's own length. 15m-4h ranges must fit inside their session; session ranges and
              daily ranges may run into the next session(s).
  n1, n2, n3  natural end points: see NATURAL below.

BREAK DEFINITIONS
  touch   first 1-minute bar trading beyond an edge (a bar beyond both edges = ambiguous, excluded)
  close   first close beyond an edge of a confirmation bar: the range's own timeframe for 15m / 30m / 1h ranges,
          1-hour bars for 4h, session and daily ranges

MEASURES (in range widths w; oriented to the broken side: "ext" = beyond the broken edge, "depth" = back into the
range from the broken edge, so depth 0.5 = mid, 1.0 = far edge, > 1 = beyond the far edge)
  tb             trading minutes from range end to the break (touch: the break bar; close: the confirmation bar)
  rej            touch only: the confirmation bar containing the break closes back inside the range
  t_ext{x}       first time ext >= x w, x in 0.25 / 0.5 / 1 / 2 (break bar included)
  t_ret_{lvl}    first time depth reaches edge / q75 (0.25) / mid / q25 (0.75) / far / range open / range close
                 (checked from the bar AFTER the break bar: inside the break bar the order of high / low is unknown)
  t_opp          first time beyond the far edge (the other side breaks)
  ext_h*, dep_h* running max ext / depth at each checkpoint (depth starts from the break bar's close)
  ext_at_mid     max ext up to and including the bar that first reaches mid (conservative MFE before mid)
  dep_at_ext1    max depth up to and including the bar that first reaches 1 w ext (MAE before 1 w extension)
  exc_up/dn_h*   max excursion above / below the RANGE CLOSE at each checkpoint (no break needed)
  t_up1, t_dn1   first time +1 w / -1 w from the range close
  t_hi, t_lo     first time trading above the range high / below the range low (no break order needed: both can count)
  pos_h*         close at the checkpoint, position in the range (0 = low, 1 = high), unoriented
  t_lvl          first time the NEXT LEVEL beyond the broken edge trades (room to run; r_up / r_dn, in widths)
  t_lvl_back     after reaching it, first 1-minute close back on the near side of that level
  jb             bar index of the break (for break-time features)
  t_go05, t_go1  after the first retest of the broken edge, first LATER minute reaching 0.5 / 1 w beyond it
  tmfe_h*        minutes from the break minute to the minute that set the max extension so far (MFE timing)
  vis_h*         separate trips beyond the broken edge so far: a new trip starts when a minute trades beyond the
                 edge after a 1-minute close at least 0.1 w back inside the range (the break itself is trip 1)
All times are trading minutes after the range end, counting the bar (a hit on the first bar = 1).
"""
import numpy as np
from numba import njit, prange

NATURAL = {   # tf -> (n1, n2, n3 labels); clock horizons for 15m-4h exist only for ranges that end before them
    "15m": ("session end", "RTH close", "11:00"), "30m": ("session end", "RTH close", "11:00"),
    "1h": ("session end", "RTH close", "11:00"), "4h": ("session end", "RTH close", "11:00"),
    "asia": ("RTH open", "session end", None), "london": ("RTH open", "session end", None),
    "overnight": ("11:00", "session end", None), "rth": ("next RTH close", None, None), "daily": ("end of week", None, None),
    "ib": ("RTH close", "session end", None),
}
HORIZONS = ("h1", "h2", "h4", "n1", "n2", "n3")
NH = len(HORIZONS)


def hlabel(tf, h):
    """Display label of horizon key h for range type tf (None = not defined)."""
    return {"h1": "1x", "h2": "2x", "h4": "4x"}.get(h) or NATURAL[tf][int(h[1]) - 1]
EXT_LV = (0.25, 0.5, 1.0, 2.0)
RET_NAMES = ("edge", "q75", "mid", "q25", "far", "open", "close")


@njit(parallel=True, cache=True)
def scan_breaks(H, L, C, clk, isend, hi, lo, ro, rc, endclk, start, hend, pc, s, cdef, conf, r_up, r_dn):
    n = hi.shape[0]
    side = np.zeros(n, np.int8)
    tb = np.full(n, np.nan, np.float32)
    rej = np.full(n, np.nan, np.float32)
    t_ext = np.full((n, 4), np.nan, np.float32)
    t_ret = np.full((n, 7), np.nan, np.float32)
    t_opp = np.full(n, np.nan, np.float32)
    ext_h = np.full((n, hend.shape[1]), np.nan, np.float32)
    dep_h = np.full((n, hend.shape[1]), np.nan, np.float32)
    ext_at_mid = np.full(n, np.nan, np.float32)
    dep_at_ext1 = np.full(n, np.nan, np.float32)
    jbo = np.full(n, -1, np.int64)
    t_lvl = np.full(n, np.nan, np.float32)
    t_lvl_back = np.full(n, np.nan, np.float32)
    t_go = np.full((n, 2), np.nan, np.float32)            # after the first retest of the edge: 0.5 w / 1 w beyond
    tmfe_h = np.full((n, hend.shape[1]), np.nan, np.float32)   # minutes from the break to the max extension so far
    vis_h = np.full((n, hend.shape[1]), np.nan, np.float32)    # separate trips beyond the broken edge so far
    elv = np.array([0.25, 0.5, 1.0, 2.0])
    for e in prange(n):
        st = start[e]
        if st < 0 or not np.isfinite(s[e]):
            continue
        hmax = -1
        for k in range(hend.shape[1]):
            if hend[e, k] > hmax:
                hmax = hend[e, k]
        if hmax < st:
            continue
        c0, p0, sc = rc[e], pc[e], s[e]
        w = hi[e] - lo[e]
        if w <= 0:
            continue
        kk = conf[e]
        jb = -1
        sd = 0
        for j in range(st, hmax + 1):
            if cdef == 0:
                hh = c0 + (H[j] - p0) * sc
                ll = c0 + (L[j] - p0) * sc
                up = hh > hi[e]
                dn = ll < lo[e]
                if up and dn:
                    sd = 2
                    jb = j
                    break
                if up:
                    sd = 1
                    jb = j
                    break
                if dn:
                    sd = -1
                    jb = j
                    break
            else:
                if isend[kk, j]:
                    cl = c0 + (C[j] - p0) * sc
                    if cl > hi[e]:
                        sd = 1
                        jb = j
                        break
                    if cl < lo[e]:
                        sd = -1
                        jb = j
                        break
        side[e] = sd
        if jb < 0:
            continue
        jbo[e] = jb
        tb[e] = clk[jb] - endclk[e] + 1
        if sd == 2:
            continue
        # oriented levels for the range open / close (depth from the broken edge, in widths)
        if sd == 1:
            lv_open = (hi[e] - ro[e]) / w
            lv_close = (hi[e] - rc[e]) / w
        else:
            lv_open = (ro[e] - lo[e]) / w
            lv_close = (rc[e] - lo[e]) / w
        rlv = np.array([0.0, 0.25, 0.5, 0.75, 1.0, lv_open, lv_close])
        # rejection: the confirmation bar containing the touch closes back inside
        if cdef == 0:
            for j in range(jb, hmax + 1):
                if isend[kk, j]:
                    cl = c0 + (C[j] - p0) * sc
                    rej[e] = 1.0 if (cl <= hi[e] and cl >= lo[e]) else 0.0
                    break
        rl = r_up[e] if sd == 1 else r_dn[e]          # distance to the next level beyond the broken edge (w)
        has_l = np.isfinite(rl)
        cb = c0 + (C[jb] - p0) * sc
        run_dep = (hi[e] - cb) / w if sd == 1 else (cb - lo[e]) / w
        run_ext = -1e9
        t_runmax = 0.0
        jr = -1                     # bar of the first retest of the broken edge
        visits = 1.0
        # a new visit needs a 1-minute close at least 0.1 w back inside the range first (filters edge chop)
        inside = (cb <= hi[e] - 0.1 * w) if sd == 1 else (cb >= lo[e] + 0.1 * w)
        for j in range(jb, hmax + 1):
            hh = c0 + (H[j] - p0) * sc
            ll = c0 + (L[j] - p0) * sc
            if sd == 1:
                ex = (hh - hi[e]) / w
                dp = (hi[e] - ll) / w
            else:
                ex = (lo[e] - ll) / w
                dp = (hh - lo[e]) / w
            if ex > run_ext:
                run_ext = ex
                t_runmax = clk[j] - clk[jb]
            if j > jb:
                if inside and ex > 0:
                    visits += 1.0
                    inside = False
                cc_ = c0 + (C[j] - p0) * sc
                if (cc_ <= hi[e] - 0.1 * w) if sd == 1 else (cc_ >= lo[e] + 0.1 * w):
                    inside = True
                if jr >= 0 and j > jr:
                    if np.isnan(t_go[e, 0]) and ex >= 0.5:
                        t_go[e, 0] = clk[j] - endclk[e] + 1
                    if np.isnan(t_go[e, 1]) and ex >= 1.0:
                        t_go[e, 1] = clk[j] - endclk[e] + 1
            if j > jb and dp > run_dep:
                run_dep = dp
            t = clk[j] - endclk[e] + 1
            for q in range(4):
                if np.isnan(t_ext[e, q]) and run_ext >= elv[q]:
                    t_ext[e, q] = t
                    if q == 2:
                        dep_at_ext1[e] = run_dep
            if has_l:
                if np.isnan(t_lvl[e]):
                    if run_ext >= rl:
                        t_lvl[e] = t
                elif np.isnan(t_lvl_back[e]):
                    cc = c0 + (C[j] - p0) * sc
                    oc = (cc - hi[e]) / w if sd == 1 else (lo[e] - cc) / w
                    if oc < rl:
                        t_lvl_back[e] = t
            if j > jb:
                for q in range(7):
                    if np.isnan(t_ret[e, q]) and dp >= rlv[q]:
                        t_ret[e, q] = t
                        if q == 0:
                            jr = j
                        if q == 2:
                            ext_at_mid[e] = run_ext
                if np.isnan(t_opp[e]) and dp > 1.0:
                    t_opp[e] = t
            for k in range(hend.shape[1]):
                if hend[e, k] == j:
                    ext_h[e, k] = run_ext
                    dep_h[e, k] = run_dep
                    tmfe_h[e, k] = t_runmax
                    vis_h[e, k] = visits
    return (side, tb, rej, t_ext, t_ret, t_opp, ext_h, dep_h, ext_at_mid, dep_at_ext1, jbo, t_lvl, t_lvl_back,
            t_go, tmfe_h, vis_h)


@njit(parallel=True, cache=True)
def scan_excursion(H, L, C, clk, hi, lo, rc, endclk, start, hend, pc, s):
    n = hi.shape[0]
    up_h = np.full((n, hend.shape[1]), np.nan, np.float32)
    dn_h = np.full((n, hend.shape[1]), np.nan, np.float32)
    pos_h = np.full((n, hend.shape[1]), np.nan, np.float32)
    t_up1 = np.full(n, np.nan, np.float32)
    t_dn1 = np.full(n, np.nan, np.float32)
    t_hi = np.full(n, np.nan, np.float32)
    t_lo = np.full(n, np.nan, np.float32)
    for e in prange(n):
        st = start[e]
        if st < 0 or not np.isfinite(s[e]):
            continue
        hmax = -1
        for k in range(hend.shape[1]):
            if hend[e, k] > hmax:
                hmax = hend[e, k]
        if hmax < st:
            continue
        w = hi[e] - lo[e]
        if w <= 0:
            continue
        c0, p0, sc = rc[e], pc[e], s[e]
        ru, rd = -1e9, -1e9
        for j in range(st, hmax + 1):
            hh = c0 + (H[j] - p0) * sc
            ll = c0 + (L[j] - p0) * sc
            u = (hh - c0) / w
            d = (c0 - ll) / w
            if u > ru:
                ru = u
            if d > rd:
                rd = d
            t = clk[j] - endclk[e] + 1
            if np.isnan(t_up1[e]) and ru >= 1.0:
                t_up1[e] = t
            if np.isnan(t_dn1[e]) and rd >= 1.0:
                t_dn1[e] = t
            if np.isnan(t_hi[e]) and hh > hi[e]:
                t_hi[e] = t
            if np.isnan(t_lo[e]) and ll < lo[e]:
                t_lo[e] = t
            for k in range(hend.shape[1]):
                if hend[e, k] == j:
                    up_h[e, k] = ru
                    dn_h[e, k] = rd
                    pos_h[e, k] = (c0 + (C[j] - p0) * sc - lo[e]) / w
    return up_h, dn_h, pos_h, t_up1, t_dn1, t_hi, t_lo
