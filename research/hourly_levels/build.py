"""
Hourly level retracements: after each hour ends, does price come back to that hour's key levels, how soon, and how
far does it go the other way first? Purely descriptive.

Source hours  the 22 one-hour bars from 18:00 to 15:00-16:00 (New York time, aligned to the 18:00 futures day; the
              16:00 hour is left out because nothing follows it in the same day).
Levels        the hour's high, 75%, mid, 25%, low (0% = low), open and close.
Start         the first price after the hour (open of the next 1-minute bar).
Windows       next hour / to 11:00 / to the RTH close (NQ, ES 16:00; GC 13:30) / to 17:00 (end of the futures day);
              plus 'RTH only' for hours that end at or before the RTH open: from the RTH open to the RTH close
              (start = RTH open), as the earlier hourly-retracement notebook measured it.
Reached       a 1-minute high at or above a level above the start, or a low at or below a level below the start.
MAE           the largest move away from the level (from the start) up to and including the minute that reaches it,
              in points and in widths of the source hour.

Output: research/output/hourly_levels/rows_<sym>.parquet (prices, not committed). One row per day x hour x level.
Run from the repo root: python3 research/hourly_levels/build.py [nq es gc]
"""
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from numba import njit

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.pivots.core import Market                       # noqa: E402
from research.ib_prior.build import add_regimes               # noqa: E402

OUT = ROOT / "research" / "output" / "hourly_levels"
OUT.mkdir(parents=True, exist_ok=True)
RTH = {"nq": (570, 960), "es": (570, 960), "gc": (500, 810)}
LEVELS = ["high", "75%", "mid", "25%", "low", "open", "close"]
NOON11 = 1020          # 11:00 in minutes after 18:00


@njit(cache=True)
def scan(h, l, s, e, p0, lv):
    K = len(lv)
    t = np.full(K, -1)
    mae = np.full(K, np.nan)
    hi, lo = -1e18, 1e18
    left = K
    for i in range(s, e):
        if h[i] > hi:
            hi = h[i]
        if l[i] < lo:
            lo = l[i]
        for k in range(K):
            if t[k] >= 0:
                continue
            if lv[k] >= p0:
                if h[i] >= lv[k]:
                    t[k] = i
                    mae[k] = max(p0 - lo, 0.0)
                    left -= 1
            elif l[i] <= lv[k]:
                t[k] = i
                mae[k] = max(hi - p0, 0.0)
                left -= 1
        if left == 0:
            break
    return t, mae


def start_loc(p, H, L):
    if p > H:
        return "above"
    if p < L:
        return "below"
    return "upper half" if p >= 0.5 * (H + L) else "lower half"


def build(sym):
    t0 = time.time()
    m = Market(sym)
    o, h, l, c = m.o, m.h, m.l, m.c
    el = m.bar_el.astype(np.int64)
    r0, r1 = ((x - 1080) % 1440 for x in RTH[sym])
    day = m.day
    ev, lv_rows = [], []
    for sess, st, en, n, ok in zip(day.index, day.start.to_numpy(), day.end.to_numpy(), day.n.to_numpy(),
                                   day.ok.to_numpy()):
        if n < 1000 or not ok:
            continue
        e = el[st:en]
        cut = lambda m_: st + int(np.searchsorted(e, m_))              # first row at or after minute m_
        rs, re_ = cut(r0), cut(r1)
        for k in range(22):
            a, b = cut(60 * k), cut(60 * k + 60)
            if b - a < 30 or b >= en:
                continue
            H, L = h[a:b].max(), l[a:b].min()
            w = H - L
            if w <= 0:
                continue
            O, C = o[a], c[b - 1]
            lv = np.array([H, L + 0.75 * w, L + 0.5 * w, L + 0.25 * w, L, O, C])
            p0, base = o[b], el[b]
            t, mae = scan(h, l, b, en, p0, lv)
            lim = [60 * k + 120 - base,
                   NOON11 - base if 60 * k + 60 < NOON11 else np.nan,
                   r1 - base if 60 * k + 60 < r1 else np.nan,
                   1380 - base]
            rth_ok = 60 * k + 60 <= r0 and re_ - rs > 0.5 * (r1 - r0)
            if rth_ok:
                pr = o[rs]
                tr, maer = scan(h, l, rs, re_, pr, lv)
            ev.append((sess, k, H, L, w, O, C, p0, start_loc(p0, H, L), "up" if C > O else "down" if C < O else "flat",
                       start_loc(o[rs], H, L) if rth_ok else ""))
            for j, name in enumerate(LEVELS):
                row = [sess, k, name, (lv[j] - p0) / w, "above" if lv[j] >= p0 else "below",
                       float(el[t[j]] - base) if t[j] >= 0 else np.nan, mae[j] / w, mae[j], *lim]
                if rth_ok:
                    row += [(lv[j] - pr) / w, "above" if lv[j] >= pr else "below",
                            float(el[tr[j]] - el[rs]) if tr[j] >= 0 else np.nan, maer[j] / w, maer[j],
                            float(r1 - el[rs])]
                else:
                    row += [np.nan, "", np.nan, np.nan, np.nan, np.nan]
                lv_rows.append(row)
    E = pd.DataFrame(ev, columns=["sess", "slot", "H", "L", "w", "O", "C", "p0", "start_loc", "hour_dir", "rth_loc"])
    E["rtype"] = "1h"
    add_regimes(E, m)                         # atr_reg, vix_band, width (vs the last 20 of the same hour)
    E["dow"] = pd.to_datetime(E.sess).dt.day_name().str[:3]
    R = pd.DataFrame(lv_rows, columns=["sess", "slot", "level", "dist", "side", "t", "mae_w", "mae_pts",
                                       "lim_next", "lim_11", "lim_rth", "lim_day",
                                       "dist_r", "side_r", "t_r", "mae_w_r", "mae_pts_r", "lim_r"])
    keep = ["sess", "slot", "w", "start_loc", "hour_dir", "rth_loc", "atr_reg", "vix_band", "width", "dow"]
    R = R.merge(E[keep], on=["sess", "slot"], how="left")
    R["sym"] = sym
    R.to_parquet(OUT / f"rows_{sym}.parquet", index=False)
    print(f"{sym}: {len(E):,} hours, {len(R):,} level rows, {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    for s in (sys.argv[1:] or ["nq", "es", "gc"]):
        build(s)
