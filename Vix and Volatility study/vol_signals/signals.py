"""Daily features and signal flags built from Vix and Volatility study/data/vol_indexes (the "fear gauge" chart's inputs).

    from vol_signals.signals import load_features, SIGNALS
    f = load_features()          # one row per NYSE trading day, index = date

Every value on date t uses only index closes up to and including t (published ~16:00-16:15 New York), so a signal
on day t can be acted on at the futures close that day (17:00) or later.

Thresholds are the ones printed on the TradingView chart. Where the chart only shows a state name, the definition
here is an assumption, marked ASSUMED; see README.md.
"""
from pathlib import Path

import numpy as np
import pandas as pd
import pandas_market_calendars as mcal

ROOT = Path(__file__).resolve().parents[2]
STUDY = Path(__file__).resolve().parents[1]
VOL = STUDY / "data" / "vol_indexes"
SYMS = ["VIX", "VIX1D", "VIX9D", "VIX3M", "VIX6M", "VXN", "VOLI", "SDEX", "TDEX", "S5FD", "NDFD", "S5TH", "S5FI"]


def load_closes():
    nyse = mcal.get_calendar("NYSE").valid_days("1990-01-01", "2026-12-31").tz_localize(None)
    cols = {}
    for s in SYMS:
        x = pd.read_csv(VOL / f"{s}.csv", parse_dates=["date"], index_col="date")["close"]
        cols[s] = x[x.index.isin(nyse)]  # Cboe publishes VIX on some holidays; keep trading days only
    return pd.DataFrame(cols).sort_index()


def rolling_rank(x, n=252):
    """IV Rank (0-100) and IV Percentile (share of the prior n days below today), as on the chart."""
    lo, hi = x.rolling(n).min(), x.rolling(n).max()
    ivr = (x - lo) / (hi - lo) * 100
    ivp = x.rolling(n + 1).apply(lambda a: (a[:-1] < a[-1]).mean() * 100, raw=True)
    return ivr, ivp


def load_features():
    c = load_closes()
    f = pd.DataFrame(index=c.index)
    f["VIX"], f["VOLI"], f["VXN"] = c.VIX, c.VOLI, c.VXN
    f["VIX/VIX3M"] = c.VIX / c.VIX3M
    f["VIX9D/VIX"] = c.VIX9D / c.VIX
    f["VIX1D/VIX"] = c.VIX1D / c.VIX
    f["VIX3M/VIX6M"] = c.VIX3M / c.VIX6M
    f["SDEX/VIX"] = c.SDEX / c.VIX
    f["SDEX/VOLI"] = c.SDEX / c.VOLI
    f["TDEX/SDEX"] = c.TDEX / c.SDEX
    f["VXN/VIX"] = c.VXN / c.VIX
    f["VOLI_IVR"], f["VOLI_IVP"] = rolling_rank(c.VOLI)
    m, s = c.VIX.rolling(30).mean(), c.VIX.rolling(30).std()
    f["VIX_z30"] = (c.VIX - m) / s
    f["S5FD"], f["NDFD"], f["S5TH"], f["S5FI"] = c.S5FD, c.NDFD, c.S5TH, c.S5FI

    # --- chart states (True/False per day; NaN where an input is missing) ---
    def flag(cond, *need):
        ok = pd.concat([f[n].notna() for n in need], axis=1).all(axis=1)
        return cond.where(ok)

    f["term_inverted"] = flag(f["VIX/VIX3M"] >= 1, "VIX/VIX3M")           # chart: >= 1 flat/inverted
    f["near_stress"] = flag(f["VIX9D/VIX"] > 1, "VIX9D/VIX")              # chart: "ABOVE 1"
    f["day_stress"] = flag(f["VIX1D/VIX"] > 1, "VIX1D/VIX")               # chart: "ABOVE 1"
    f["back_inverted"] = flag(f["VIX3M/VIX6M"] >= 1, "VIX3M/VIX6M")       # ASSUMED threshold 1 (chart: .95 normal)
    f["skew_capitulation"] = flag(f["SDEX/VIX"] < 2, "SDEX/VIX")          # chart: capitulation < 2
    f["skew_stress"] = flag(f["SDEX/VIX"] < 3, "SDEX/VIX")                # ASSUMED: chart says STRESS at 2.66
    f["tail_crowded"] = flag(f["TDEX/SDEX"] >= 0.29, "TDEX/SDEX")         # chart: crowded >= 0.29
    f["tech_stress"] = flag(f["VXN/VIX"] >= 1.37, "VXN/VIX")              # chart: tech stress >= 1.37
    f["iv_high"] = flag(f["VOLI_IVP"] >= 90, "VOLI_IVP")                  # ASSUMED: chart says IV HIGH at IVP 90%
    f["vix_spike"] = flag(f["VIX_z30"] >= 2, "VIX_z30")                   # ASSUMED: z-score dots above +2
    f["breadth_washout"] = flag(f["S5FD"] <= 10, "S5FD")                  # ASSUMED
    lo10 = f["S5FD"].rolling(10).min()
    f["breadth_thrust"] = flag((f["S5FD"] >= 90) & (lo10 <= 25), "S5FD")  # ASSUMED: chart says THRUST at 95
    # Rolling-percentile versions of the three fixed lines that drift over time. Percentile = share of the prior
    # 252 trading days below today (as IV Percentile). Cut-offs chosen to fire about as often as the fixed lines
    # did overall (not fitted to returns): SDEX/VIX < 2 on ~3% of days, TDEX/SDEX >= 0.29 ~11%, VXN/VIX >= 1.37 ~8%.
    for col, short in (("SDEX/VIX", "skew"), ("TDEX/SDEX", "tail"), ("VXN/VIX", "tech")):
        _, f[f"{short}_pct"] = rolling_rank(f[col])
    f["skew_capitulation_pct"] = flag(f["skew_pct"] <= 3, "skew_pct")
    f["tail_crowded_pct"] = flag(f["tail_pct"] >= 90, "tail_pct")
    f["tech_stress_pct"] = flag(f["tech_pct"] >= 92, "tech_pct")
    stress = ["term_inverted", "near_stress", "skew_stress", "tail_crowded", "tech_stress", "iv_high"]
    f["stress_count"] = f[stress].astype(float).sum(axis=1, min_count=len(stress))
    return f


# Signals tested as events. kind="on": the day the state switches on; "off": the day it switches off
# (e.g. term structure back to normal - the chart's triangles). cooldown: days the state must have been in
# the opposite condition before, so one episode is counted once.
SIGNALS = {
    "term_inverted": dict(kind="on", desc="VIX/VIX3M rises to >= 1 (term structure inverts)"),
    "term_normalises": dict(state="term_inverted", kind="off", desc="VIX/VIX3M falls back below 1"),
    "near_stress": dict(kind="on", desc="VIX9D/VIX rises above 1"),
    "day_stress": dict(kind="on", desc="VIX1D/VIX rises above 1 (2022+)"),
    "back_inverted": dict(kind="on", desc="VIX3M/VIX6M rises to >= 1"),
    "skew_capitulation": dict(kind="on", desc="SDEX/VIX falls below 2"),
    "skew_recovers": dict(state="skew_capitulation", kind="off", desc="SDEX/VIX back above 2"),
    "skew_stress": dict(kind="on", desc="SDEX/VIX falls below 3"),
    "tail_crowded": dict(kind="on", desc="TDEX/SDEX rises to >= 0.29"),
    "tail_uncrowds": dict(state="tail_crowded", kind="off", desc="TDEX/SDEX falls back below 0.29"),
    "tech_stress": dict(kind="on", desc="VXN/VIX rises to >= 1.37"),
    "iv_high": dict(kind="on", desc="VOLI IV percentile reaches >= 90"),
    "vix_spike": dict(kind="on", desc="VIX 30-day z-score reaches >= 2"),
    "breadth_washout": dict(kind="on", desc="S5FD falls to <= 10 (2017+)"),
    "breadth_thrust": dict(kind="on", desc="S5FD >= 90 within 10 days of <= 25 (2017+)"),
    # rolling-percentile versions (compare with the fixed-line versions above)
    "skew_capitulation_pct": dict(kind="on", desc="SDEX/VIX at or below its 3rd percentile of the past year"),
    "skew_recovers_pct": dict(state="skew_capitulation_pct", kind="off", desc="SDEX/VIX back above its 3rd pct"),
    "tail_crowded_pct": dict(kind="on", desc="TDEX/SDEX at or above its 90th percentile of the past year"),
    "tail_uncrowds_pct": dict(state="tail_crowded_pct", kind="off", desc="TDEX/SDEX back below its 90th pct"),
    "tech_stress_pct": dict(kind="on", desc="VXN/VIX at or above its 92nd percentile of the past year"),
}


def events(f, name, cooldown=None):
    """Dates a signal fires: the state switches on (or off) after `cooldown` days in the opposite condition
    (default 5 for "on" signals, 2 for "off" signals)."""
    spec = SIGNALS[name]
    if cooldown is None:
        cooldown = 5 if spec["kind"] == "on" else 2
    s = f[spec.get("state", name)]
    valid = s.notna()
    x = s.fillna(False).astype(bool)
    if spec["kind"] == "off":
        x = ~x
    prior_opposite = (~x).astype(int).rolling(cooldown).min().shift(1) == 1
    fire = x & prior_opposite & valid & valid.shift(1, fill_value=False)
    return f.index[fire]
