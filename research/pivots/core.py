"""Shared pieces for the pivot studies: periods (futures day / week), roll exclusions, pivot formulas, path events.

Data: research/data/futures_1min_15y.parquet via load_15y (NQ 2010-, ES 2011-, GC 2013-, all to 2026-12-09),
New York time, raw front-month prices (not back-adjusted).

Periods
    day   the futures day, 18:00 -> 17:00 ET, labelled by the date it ends (column `sess` of the 15y data)
    week  Sunday 18:00 -> Friday 17:00 ET, labelled by its Monday
Levels for a period come from the PREVIOUS period's high / low / close (and open, for nothing here), exactly as a
TradingView daily / weekly pivot on a futures chart.

Rolls
    The data are raw front-month, so a period whose levels come from the old contract and whose prices come from the
    new one is wrong by the roll gap (NQ / ES ~0.3-1%, GC up to 2%). Every period that contains a roll session, and
    the period after it, is dropped. NQ / ES roll sessions: Vix and Volatility study/vol_signals/rolls.csv (checked
    against independent prices there). GC: detected here as the largest session-open jump in the last 8 days of
    Jan / Mar / May / Jul / Nov (gold rolls 2-3 sessions before those month ends); from 2020 these jumps are 0.5-2%
    and unmistakable, before 2020 contango was 0.1-0.3% so a missed roll there moves levels by a few ticks.
Partial sessions (holidays, < 1,000 one-minute bars) are dropped as the evaluated day and as the source day.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from research.scripts.build_15y import load_15y  # noqa: E402

RESULTS = Path(__file__).resolve().parent / "results"
ROLLS = ROOT / "Vix and Volatility study" / "vol_signals" / "rolls.csv"
DEV_END = pd.Timestamp("2022-12-31")
SYMBOLS = ("nq", "es", "gc")
MIN_BARS = 1000


# ----------------------------------------------------------------------------------------------- levels
FLOOR = ["S5", "S4", "S3", "S2", "S1", "PP", "R1", "R2", "R3", "R4", "R5"]
CAM = ["L5", "L4", "L3", "L2", "L1", "C", "H1", "H2", "H3", "H4", "H5"]


def floor_levels(H, L, C):
    """Floor pivots as the Daily Floor Pivots indicator draws them (R1-R3 are the textbook / TradingView
    'Traditional' values; R4 = R3 + range and R5 = R4 + range are the indicator's own extension - TradingView's
    Traditional R4 is 3PP + (H - 3L), i.e. R3 + (PP - L), which sits lower)."""
    R = H - L
    pp = (H + L + C) / 3
    r1, s1 = 2 * pp - L, 2 * pp - H
    r2, s2 = pp + R, pp - R
    r3, s3 = H + 2 * (pp - L), L - 2 * (H - pp)
    r4, s4 = r3 + R, s3 - R
    r5, s5 = r4 + R, s4 - R
    return np.stack([s5, s4, s3, s2, s1, pp, r1, r2, r3, r4, r5], axis=-1)


def cam_levels(H, L, C):
    """Camarilla: H1-H4 / L1-L4 = C +/- range x 1.1/12, 1.1/6, 1.1/4, 1.1/2 (the original equation); H5 = (H/L) x C
    and L5 = C - (H5 - C) (the common 'breakout target' extension). The centre is the prior close."""
    R = H - L
    k = np.array([1.1 / 12, 1.1 / 6, 1.1 / 4, 1.1 / 2])
    hi = C[:, None] + R[:, None] * k
    lo = C[:, None] - R[:, None] * k
    h5 = H / L * C
    l5 = C - (h5 - C)
    return np.column_stack([l5, lo[:, ::-1], C, hi, h5])


TYPES = {"floor": (FLOOR, floor_levels), "camarilla": (CAM, cam_levels)}


# ----------------------------------------------------------------------------------------------- data
def gc_roll_sessions(day):
    """Largest session-open jump (open minus prior close, relative to its recent typical size) in the last 8 days of
    each gold roll month."""
    s = day.copy()
    s["jump"] = s.O - s.C.shift()
    scale = s.jump.abs().rolling(250, min_periods=20).median().shift()
    s["score"] = s.jump / scale
    out = []
    for y in range(s.index.min().year, s.index.max().year + 1):
        for m in (1, 3, 5, 7, 11):
            end = pd.Timestamp(y, m, 1) + pd.offsets.MonthEnd(0)
            w = s.loc[end - pd.Timedelta(days=8): end + pd.Timedelta(days=3)].dropna(subset=["score"])
            if len(w) >= 3:
                out.append(w.score.idxmax())
    return pd.DatetimeIndex(out)


def roll_sessions(sym, day):
    if sym == "gc":
        return gc_roll_sessions(day)
    r = pd.read_csv(ROLLS, parse_dates=["roll_sess"])
    return pd.DatetimeIndex(r.loc[r.symbol == sym, "roll_sess"])


class Market:
    """One symbol's 1-minute arrays plus its day and week tables (start / end row of each period in the arrays)."""

    def __init__(self, sym):
        d = load_15y(sym).sort_values("ts").reset_index(drop=True)
        self.sym = sym
        self.ts = d.ts.to_numpy()
        self.mins = (d.ts.dt.hour * 60 + d.ts.dt.minute).to_numpy().astype(np.int16)   # minute of the clock day, ET
        self.o, self.h, self.l, self.c = (d[k].to_numpy() for k in ("open", "high", "low", "close"))
        sess = d.sess.to_numpy()
        # day table
        b = np.flatnonzero(np.r_[True, sess[1:] != sess[:-1]])
        e = np.r_[b[1:], len(d)]
        day = pd.DataFrame({"start": b, "end": e, "n": e - b}, index=pd.DatetimeIndex(sess[b], name="date"))
        self._ohlc(day)
        rolls = roll_sessions(sym, day)
        self.rolls = rolls
        bad = (day.n < MIN_BARS) | day.index.isin(rolls)
        # a day is usable when it and the day its levels come from are clean
        day["ok"] = ~bad & ~bad.shift(1, fill_value=True)
        self.day = day
        # per bar: weekday of its session (Mon = 0) and minutes since its session opened (18:00 ET = 0)
        self.bar_wd = np.repeat(day.index.dayofweek.to_numpy(), day.n.to_numpy()).astype(np.int8)
        self.bar_el = ((self.mins.astype(np.int32) - 1080) % 1440).astype(np.int16)
        # week table: weeks labelled by Monday of the session date
        wk = (day.index - pd.to_timedelta(day.index.dayofweek, unit="D")).normalize()
        g = day.groupby(wk)
        week = pd.DataFrame({"start": g.start.min(), "end": g.end.max(), "days": g.size(),
                             "roll": g.apply(lambda x: x.index.isin(rolls).any())})
        week.index.name = "date"
        week["n"] = week.end - week.start
        self._ohlc(week)
        last_wd = day.groupby(wk).apply(lambda x: x.index.max().dayofweek)
        unfinished = pd.Series(False, index=week.index)
        unfinished.iloc[-1] = last_wd.iloc[-1] < 4            # the week still trading when the data end
        badw = week.roll | (week.days < 3)
        week = week[~unfinished]
        badw = badw[~unfinished]
        week["ok"] = ~badw & ~badw.shift(1, fill_value=True)
        self.week = week

    def _ohlc(self, t):
        s, e = t.start.to_numpy(), t.end.to_numpy()
        t["O"] = self.o[s]
        t["C"] = self.c[e - 1]
        t["H"] = np.maximum.reduceat(self.h, s)
        t["L"] = np.minimum.reduceat(self.l, s)

    def periods(self, kind):
        """Period table with the prior period's H / L / C attached, usable rows only."""
        t = self.day if kind == "day" else self.week
        t = t.copy()
        for k in ("H", "L", "C", "O"):
            t["p" + k] = t[k].shift(1)
        t["pR"] = t.pH - t.pL
        t = t[t.ok & t.pR.gt(0)].copy()
        t["split"] = np.where(t.index <= DEV_END, "dev", "oot")
        return t


def levels_for(t, typ):
    names, fn = TYPES[typ]
    return names, fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())


# ----------------------------------------------------------------------------------------------- path events
def first_touch(h, l, o, p):
    """Index of the first bar that reaches each level p from the open's side (-1 = never). h, l: one period's bars."""
    above = p > o
    rmax = np.maximum.accumulate(h)
    rmin = np.minimum.accumulate(l)
    tu = np.searchsorted(rmax, p, side="left")             # first j with running high >= p
    td = np.searchsorted(-rmin, -p, side="left")           # first j with running low <= p
    t = np.where(above, tu, td)
    t[(t >= len(h)) | (p == o)] = -1
    return t


def first_after(h, l, t, up, dn):
    """For each event: which of `up` (high >= up) and `dn` (low <= dn) is reached first strictly after bar t.
    Returns +1 (up first), -1 (down first), 0 (neither by the end of the period); ties inside one bar count as 0."""
    n = len(h)
    idx = np.arange(n)
    after = idx[None, :] > t[:, None]
    hu = (h[None, :] >= up[:, None]) & after
    hd = (l[None, :] <= dn[:, None]) & after
    ju = np.where(hu.any(1), hu.argmax(1), n)
    jd = np.where(hd.any(1), hd.argmax(1), n)
    return np.where(ju < jd, 1, np.where(jd < ju, -1, 0))
