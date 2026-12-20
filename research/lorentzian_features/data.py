"""1-hour bars for the feature search. Cached under research/lorentzian_features/cache/ (gitignored).

    nq_1h()            NQ research dataset 2020-2026, back-adjusted, with buy/sell volume and delta
    lockbox_1h(sym)    15-year file (nq / es / gc), raw front-month, OHLCV only, sessions <= 2023-12-31

Bars are clock-aligned inside 18:00-ET sessions (never straddle the session boundary), like build_15y.resample.
"""
from pathlib import Path
import sys

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
CACHE = Path(__file__).resolve().parent / "cache"
CACHE.mkdir(exist_ok=True)

SPLITS = {
    "select":  ("2020-01-01", "2023-12-31"),
    "confirm": ("2024-01-01", "2025-07-09"),
    "oot":     ("2025-07-10", "2026-11-24"),
    "lockbox": ("2012-01-01", "2019-12-31"),
}


def _bars(df, rule, extra=()):
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    agg.update({c: "sum" for c in extra})
    g = df.set_index("ts").groupby("sess").resample(rule, label="left", closed="left").agg(agg)
    g = g.dropna(subset=["open"]).reset_index()
    return g.sort_values("ts").reset_index(drop=True)


def nq_bars(tf="1h", rebuild=False):
    """NQ research dataset, back-adjusted, partial sessions dropped, bar size tf ('1min', '2min', '5min', '15min',
    '1h'), with buy/sell volume and delta."""
    out = CACHE / f"nq_{tf}_2020_2026_adj.parquet"
    if out.exists() and not rebuild:
        return pd.read_parquet(out)
    from research.scripts.load import load
    m = load("all", adjusted=True, drop_partial=True)
    cols = ["ts", "sess", "open", "high", "low", "close", "volume", "buy_vol", "sell_vol", "delta"]
    if tf == "1min":
        h = m[cols].sort_values("ts").reset_index(drop=True)
    else:
        h = _bars(m, tf, extra=("buy_vol", "sell_vol", "delta"))
    h.to_parquet(out, index=False)
    return h


def nq_1h(rebuild=False):
    return nq_bars("1h", rebuild)


def lockbox_1h(sym="nq", rebuild=False):
    out = CACHE / f"{sym}_1h_2011_2023_raw.parquet"
    if out.exists() and not rebuild:
        return pd.read_parquet(out)
    from research.scripts.build_15y import load_15y
    m = load_15y(sym)
    # one extra year in front so indicators are warm when the lockbox starts
    m = m[(m.sess >= "2011-01-01") & (m.sess <= "2023-12-31")]
    sess_bars = m.groupby("sess").ts.transform("size")
    m = m[sess_bars >= 1200]                       # same rule as partial_sess in the research dataset
    h = _bars(m, "1h")
    h.to_parquet(out, index=False)
    return h


def rth_mask(h):
    """Bars that open 09:30-15:59 ET (regular trading hours)."""
    t = h.ts.dt.hour * 60 + h.ts.dt.minute
    return ((t >= 9 * 60 + 30) & (t < 16 * 60)).to_numpy()


def split_mask(h, name):
    a, b = SPLITS[name]
    return ((h.sess >= a) & (h.sess <= b)).to_numpy()


if __name__ == "__main__":
    h = nq_1h(rebuild=True)
    print(h.shape, h.ts.iloc[0], h.ts.iloc[-1])
    for s in ("select", "confirm", "oot"):
        print(s, split_mask(h, s).sum())
