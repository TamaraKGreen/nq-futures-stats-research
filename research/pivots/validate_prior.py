"""Check the earlier pivot work by rebuilding it independently.

    python3 research/pivots/validate_prior.py

1. The NQ floor pivot notebook (research/prior_work/notebooks/HODLOD_IB_Time_Based_Ranges__Session_Analysis_6.ipynb,
   cells 23-24), whose numbers are hard-coded in the Daily Floor Pivots indicator's tables:
   levels from the prior futures day (18:00-17:00), touches = any 1-minute bar of NY RTH (09:30-16:00, the 16:00 bar
   included) whose high-low range contains the level; "closed beyond" = the RTH close beyond the level, on all days.
   (The notebook's code as saved marks a level "closed beyond" when ANY RTH 1-minute close is beyond it, which gives
   about the touch rate; its printed numbers, which the indicator shows, match the RTH close instead - so the saved
   output came from a different version of the code. We reproduce the printed numbers.)
   a) replicated as written, including how it groups days: (time - 7h).normalize() makes Sunday evening its own
      "date", so every Monday's previous day is that Sunday stub, whose 18:00-17:00 window is empty and the Monday
      is skipped;
   b) corrected: Mondays included (levels from Friday), roll days and partial sessions dropped, data to 2026-12-09,
      NQ / ES / GC.
2. The Volatility Adjusted Pivots study (Vix and Volatility study/vol_signals/pivots_study.py): touch and hold rates
   of raw Floor and Camarilla levels on futures days, recomputed from the 1-minute data, against its
   results/pivots_levels.csv (strength 0, all days).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.core import RESULTS, Market, ROOT, floor_levels, cam_levels  # noqa: E402

NAMES7 = ["S3", "S2", "S1", "PP", "R1", "R2", "R3"]
NOTEBOOK = {"R3": (5.12, 3.06), "R2": (15.55, 10.07), "R1": (38.88, 24.46), "PP": (57.49, None),
            "S1": (35.41, 18.65), "S2": (16.08, 7.98), "S3": (7.25, 3.42)}   # touch %, closed-beyond %, 2482 days


def rth_touch_table(m, days, src_idx):
    """For each evaluated day (rows of m.day at `days`) with levels from day `src_idx`: RTH touch / closed-beyond."""
    D = m.day
    H, L, C = (D[k].to_numpy()[src_idx] for k in ("H", "L", "C"))
    lv = floor_levels(H, L, C)[:, 2:9]                          # S3..R3
    out_t, out_c, keep = [], [], []
    for k, i in enumerate(days):
        s, e = D.start.iat[i], D.end.iat[i]
        mm = m.mins[s:e]
        r = (mm >= 570) & (mm <= 960)                           # 09:30 .. 16:00 bar, as the notebook's .loc slice
        if not r.any():
            keep.append(False)
            out_t.append(np.zeros(7, bool)); out_c.append(np.zeros(7, bool))
            continue
        h, l, c = m.h[s:e][r], m.l[s:e][r], m.c[s:e][r]
        p = lv[k]
        out_t.append(((l[:, None] <= p) & (h[:, None] >= p)).any(0))
        cb = np.where(np.arange(7) >= 4, c[-1] > p, c[-1] < p)     # RTH close (16:00 bar) beyond the level
        cb[3] = False
        out_c.append(cb)
        keep.append(True)
    return np.array(out_t), np.array(out_c), np.array(keep)


def notebook_as_written(m):
    """Reproduce the notebook's day loop on the raw 15y NQ export (2013-01-01 to its end, 2025-03-14)."""
    D = m.day
    ts = pd.to_datetime(m.ts)
    nb_date = (ts.tz_localize(None) - pd.Timedelta(hours=7)).normalize()
    raw_end = pd.Timestamp("2025-03-14 23:59")
    sel = (ts.tz_localize(None) >= "2013-01-01") & (ts.tz_localize(None) <= raw_end)
    dates = np.unique(nb_date[sel])
    # previous-day window [prev 18:00 - 1 day, prev 17:00] = our futures day labelled prev, if it exists
    dpos = {d: i for i, d in enumerate(D.index)}
    days, src = [], []
    for a, b in zip(dates[:-1], dates[1:]):
        a, b = pd.Timestamp(a), pd.Timestamp(b)
        if a not in dpos or b not in dpos:   # prev window empty (a is a Sunday stub) or no session for b
            continue
        if b < pd.Timestamp("2013-01-02"):
            continue
        days.append(dpos[b]); src.append(dpos[a])
    t, c, keep = rth_touch_table(m, np.array(days), np.array(src))
    return t[keep], c[keep], D.index[np.array(days)][keep]


def corrected(m, end=None):
    D = m.day
    i = np.flatnonzero(D.ok.to_numpy())
    i = i[i > 0]
    if end is not None:
        i = i[D.index[i] <= end]
    t, c, keep = rth_touch_table(m, i, i - 1)
    return t[keep], c[keep], D.index[i][keep]


def pct(x):
    return np.round(100 * x.mean(0), 2)


def part1():
    rows = []
    m = Market("nq")
    t, c, dates = notebook_as_written(m)
    print(f"\n1a. notebook as written: {len(dates)} days {dates.min().date()} -> {dates.max().date()} "
          f"(notebook: 2482); weekdays evaluated: {pd.Series(dates.day_name()).value_counts().to_dict()}")
    tt, cc = pct(t), pct(c)
    for j, n in enumerate(NAMES7):
        nb = NOTEBOOK[n]
        rows.append(dict(check="notebook_as_written", symbol="nq", level=n, days=len(dates), touch=tt[j],
                         closed_beyond=cc[j] if n != "PP" else np.nan, notebook_touch=nb[0], notebook_closed=nb[1]))
    for sym in ("nq", "es", "gc"):
        mm = m if sym == "nq" else Market(sym)
        for label, end in (("corrected_2013_2025-03", pd.Timestamp("2025-03-14")), ("corrected_all", None)):
            if sym != "nq" and label != "corrected_all":
                continue
            t, c, dates = corrected(mm, end)
            if label == "corrected_2013_2025-03":
                keep = dates >= "2013-01-02"
                t, c, dates = t[keep], c[keep], dates[keep]
            mon = dates.dayofweek == 0
            tt, cc, tm = pct(t), pct(c), pct(t[mon])
            for j, n in enumerate(NAMES7):
                rows.append(dict(check=label, symbol=sym, level=n, days=len(dates), touch=tt[j],
                                 closed_beyond=cc[j] if n != "PP" else np.nan, monday_touch=tm[j],
                                 notebook_touch=NOTEBOOK[n][0] if sym == "nq" else np.nan))
    return pd.DataFrame(rows)


def part2():
    old = pd.read_csv(ROOT / "Vix and Volatility study" / "vol_signals" / "results" / "pivots_levels.csv")
    old = old[(old.strength == 0) & (old.period == "all") & (old.regime == "all")]
    rows = []
    for sym in ("nq", "es"):
        m = Market(sym)
        t = m.periods("day")
        t = t[t.index >= "2010-07-01"]
        O, H, L, C = (t[k].to_numpy() for k in ("O", "H", "L", "C"))
        for typ, fn, names, mapping in (
                ("Floor", floor_levels, ["S3", "S2", "S1", "PP", "R1", "R2", "R3"], slice(2, 9)),
                ("Camarilla", cam_levels, ["S4", "S3", "S2", "S1", "R1", "R2", "R3", "R4"], [1, 2, 3, 4, 6, 7, 8, 9])):
            lv = fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())[:, mapping]
            above = lv >= O[:, None]
            touched = np.where(above, H[:, None] >= lv, L[:, None] <= lv)
            held = touched & np.where(above, C[:, None] < lv, C[:, None] > lv)
            for j, n in enumerate(names):
                o = old[(old.symbol == sym) & (old.type == typ) & (old.level == n)]
                rows.append(dict(symbol=sym, type=typ, level=n, days=len(t), touch=touched[:, j].mean(),
                                 hold=held[:, j].sum() / touched[:, j].sum(),
                                 old_days=o.days.iat[0] if len(o) else np.nan,
                                 old_touch=o.touch.iat[0] if len(o) else np.nan,
                                 old_hold=o.hold.iat[0] if len(o) else np.nan))
    r = pd.DataFrame(rows)
    r["touch_diff"] = r.touch - r.old_touch
    r["hold_diff"] = r.hold - r.old_hold
    return r


def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    pd.set_option("display.width", 220)
    p1 = part1()
    p1.to_csv(RESULTS / "validate_notebook.csv", index=False)
    print(p1.to_string(index=False))
    p2 = part2()
    p2.to_csv(RESULTS / "validate_vol_pivots.csv", index=False, float_format="%.4f")
    print("\n2. Volatility Adjusted Pivots study, raw levels, futures days (new = 1-minute rebuild, old = its csv)")
    print(p2.round(4).to_string(index=False))


if __name__ == "__main__":
    main()
