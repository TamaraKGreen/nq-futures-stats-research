"""Build one row per (period, level): did price reach the level, when, and what it did next.

    python3 research/pivots/events.py            # -> research/pivots/results/events.parquet (not committed)

Level sets per period (levels from the previous period's H / L / C, see core.py):
    floor / camarilla, grid "real"       the pivots themselves
    floor / camarilla, grid "shift0.25" / "shift0.5" / "shift0.618" / "shift0.75"
                                         placebo grids: every pivot moved the given fraction of the way to the next
                                         pivot up. Same spacing, same day, same distances in aggregate - but not
                                         at a pivot. shift0.5 / shift0.618 are also the indicator's inter-pivot
                                         golden zone edges.
    fib, grid "real"                     prior range 50% and 61.8% from the low (the indicator's main golden zone)

Per level:
    side        above (level above the period open, reached from below) / below
    dist        (level - open) / prior range
    touched     the period's price reached it (from the open's side)
    t_el        minutes from the period open to the first touch (day: 0 = 18:00; week: 0 = Sunday 18:00, each
                session adds 1,440), NaN if not touched
    touch_hour  clock hour (ET) of the first touch; touch_wd weekday of the session of the first touch (Mon = 0)
    hold        touched and the period closed back on the open's side of the level
    race_next   after the first touch (from the next bar on): +1 reached the next level further out first
                (continuation), -1 the next level back toward the open first (reversal), 0 neither / same bar
    chance_rev  the reversal probability of a driftless random walk for those distances: (outer - level) /
                (outer - inner)
    race_k10 / race_k25   the same race with symmetric barriers at +/- 0.10 / 0.25 x prior range (chance 0.5)
    near_week   day levels only: distance to the nearest weekly floor or camarilla level, in prior-day ranges
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market, first_after, first_touch  # noqa: E402

SHIFTS = (0.25, 0.5, 0.618, 0.75)
KS = (0.10, 0.25)


def level_defs(t):
    """Arrays (n periods x M levels): price, lower / upper neighbour; and per-column metadata."""
    P, LO, UP, meta = [], [], [], []
    for typ, (names, fn) in TYPES.items():
        lv = fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())
        grids = [("real", lv, names)]
        for f in SHIFTS:
            sh = lv[:, :-1] + f * (lv[:, 1:] - lv[:, :-1])
            grids.append((f"shift{f}", sh, [f"{a}+{f}" for a in names[:-1]]))
        for g, x, nm in grids:
            K = x.shape[1]
            for i in range(K):
                lo = x[:, i - 1] if i > 0 else 2 * x[:, i] - x[:, i + 1]
                up = x[:, i + 1] if i < K - 1 else 2 * x[:, i] - x[:, i - 1]
                P.append(x[:, i]); LO.append(lo); UP.append(up)
                meta.append((typ, g, nm[i], i))
    R = t.pR.to_numpy()
    for name, k in (("fib50", 0.5), ("fib618", 0.618)):
        x = t.pL.to_numpy() + k * R
        P.append(x); LO.append(np.full_like(x, np.nan)); UP.append(np.full_like(x, np.nan))
        meta.append(("fib", "real", name, -1))
    return np.column_stack(P), np.column_stack(LO), np.column_stack(UP), pd.DataFrame(
        meta, columns=["type", "grid", "level", "idx"])


def weekly_levels_by_day(m, day_t):
    """For each day period: all of its week's real floor + camarilla levels (NaN where the week is unusable)."""
    w = m.periods("week")
    lv = np.column_stack([TYPES[k][1](w.pH.to_numpy(), w.pL.to_numpy(), w.pC.to_numpy()) for k in TYPES])
    wk = (day_t.index - pd.to_timedelta(day_t.index.dayofweek, unit="D")).normalize()
    pos = w.index.get_indexer(wk)
    out = np.full((len(day_t), lv.shape[1]), np.nan)
    out[pos >= 0] = lv[pos[pos >= 0]]
    return out


def build(sym, kind):
    m = Market(sym)
    t = m.periods(kind)
    P, LO, UP, meta = level_defs(t)
    n, M = P.shape
    O, C, R = t.O.to_numpy(), t.C.to_numpy(), t.pR.to_numpy()
    starts, ends = t.start.to_numpy(), t.end.to_numpy()
    wk = weekly_levels_by_day(m, t) if kind == "day" else None

    touched = np.zeros((n, M), bool)
    t_el = np.full((n, M), np.nan)
    hour = np.full((n, M), -1, np.int8)
    wd = np.full((n, M), -1, np.int8)
    race_next = np.zeros((n, M), np.int8)
    race_k = {k: np.zeros((n, M), np.int8) for k in KS}
    has_next = (meta.idx >= 0).to_numpy()
    for r in range(n):
        s, e = starts[r], ends[r]
        h, l = m.h[s:e], m.l[s:e]
        p = P[r]
        ft = first_touch(h, l, O[r], p)
        hit = ft >= 0
        touched[r] = hit
        if not hit.any():
            continue
        j = np.flatnonzero(hit)
        tb = ft[j]
        el = m.bar_el[s + tb].astype(float)
        if kind == "week":
            el = el + 1440.0 * m.bar_wd[s + tb]
        t_el[r, j] = el
        hour[r, j] = m.mins[s + tb] // 60
        wd[r, j] = m.bar_wd[s + tb]
        jn = j[has_next[j]]
        if len(jn):
            race_next[r, jn] = first_after(h, l, ft[jn], UP[r, jn], LO[r, jn])
        for k in KS:
            race_k[k][r, j] = first_after(h, l, tb, p[j] + k * R[r], p[j] - k * R[r])

    above = P > O[:, None]
    flip = np.where(above, 1, -1)                     # +1 race result = continuation for a level above the open
    hold = touched & np.where(above, C[:, None] < P, C[:, None] > P)
    span = UP - LO
    chance_rev = np.where(above, (UP - P) / span, (P - LO) / span)
    near = None
    if wk is not None:
        near = np.nanmin(np.abs(P[:, :, None] - wk[:, None, :]), axis=2) / R[:, None]

    rows = pd.DataFrame({
        "symbol": sym, "kind": kind,
        "date": np.repeat(t.index.to_numpy(), M),
        "split": np.repeat(t.split.to_numpy(), M),
        "type": np.tile(meta.type.to_numpy(), n), "grid": np.tile(meta.grid.to_numpy(), n),
        "level": np.tile(meta.level.to_numpy(), n),
        "side": np.where(above, "above", "below").ravel(),
        "dist": ((P - O[:, None]) / R[:, None]).ravel(),
        "touched": touched.ravel(), "t_el": t_el.ravel(), "touch_hour": hour.ravel(), "touch_wd": wd.ravel(),
        "hold": hold.ravel(),
        "race_next": (race_next * flip).ravel().astype(np.int8),
        "chance_rev": np.where(has_next[None, :], chance_rev, np.nan).ravel(),
        "race_k10": (race_k[0.10] * flip).ravel().astype(np.int8),
        "race_k25": (race_k[0.25] * flip).ravel().astype(np.int8),
    })
    if near is not None:
        rows["near_week"] = near.ravel()
    rows = rows[np.isfinite(rows.dist.to_numpy()) & (rows.dist.to_numpy() != 0)]
    for c in ("symbol", "kind", "split", "type", "grid", "level", "side"):
        rows[c] = rows[c].astype("category")
    print(f"{sym} {kind}: {n} periods {t.index.min().date()} -> {t.index.max().date()}, {len(rows):,} level rows")
    return rows


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    parts = [build(s, k) for s in SYMBOLS for k in ("day", "week")]
    ev = pd.concat(parts, ignore_index=True)
    for c in ("symbol", "kind", "split", "type", "grid", "level", "side"):
        ev[c] = ev[c].astype(str).astype("category")
    ev.to_parquet(RESULTS / "events.parquet", index=False, compression="zstd")
    print(f"wrote {RESULTS / 'events.parquet'} ({len(ev):,} rows)")


if __name__ == "__main__":
    main()
