# Volatility indexes (daily)

Daily open/high/low/close for the S&P 500 and Nasdaq-100 volatility indexes behind the "fear gauge" chart.
One CSV per index, columns `date,open,high,low,close`. `date` is the US trading day (no time, no timezone):
the value is that day's official close.

| File | Index | What it measures | Source | Coverage |
|---|---|---|---|---|
| `VIX.csv` | Cboe VIX | 30-day S&P 500 implied volatility | Cboe | 1990-01-02 → 2026-11-27 |
| `VIX1D.csv` | Cboe VIX1D | Same-day (1-day) S&P 500 implied volatility | Cboe | 2022-05-13 → 2026-11-27 |
| `VIX9D.csv` | Cboe VIX9D | 9-day S&P 500 implied volatility | Cboe | 2011-01-04 → 2026-11-27 |
| `VIX3M.csv` | Cboe VIX3M | 3-month S&P 500 implied volatility | Cboe | 2009-09-18 → 2026-11-27 |
| `VIX6M.csv` | Cboe VIX6M | 6-month S&P 500 implied volatility | Cboe | 2008-01-02 → 2026-11-27 |
| `VXN.csv` | Cboe VXN | 30-day Nasdaq-100 implied volatility | Cboe | 2009-09-14 → 2026-11-27 |
| `VOLI.csv` | Nations VolDex | 30-day at-the-money SPY implied volatility (no skew) | TradingView `NASDAQ:VOLI` export | 2013-06-21 → 2026-11-27 |
| `SDEX.csv` | Nations SkewDex | Price of 30-day 1-standard-deviation SPY puts (normal downside protection) | TradingView `NASDAQ:SDEX` export | 2013-06-21 → 2026-11-27 |
| `TDEX.csv` | Nations TailDex | Price of 30-day 3-standard-deviation SPY puts (crash protection) | TradingView `NASDAQ:TDEX` export | 2013-06-21 → 2026-11-27 |

## Where the files came from

- **Cboe files**: `https://cdn.cboe.com/api/global/us_indices/daily_prices/<SYMBOL>_History.csv` (redirects to
  `cdn-api.cboe.com`). Free, full history. Re-download to update.
- **Nations files** (VOLI, SDEX, TDEX): Cboe does not host them, and the Nations Indexes site requires a paid
  membership for history. These were exported from TradingView (chart menu → Export chart data, daily bars).
  TradingView timestamps (Unix seconds at the 09:30 New York open) were converted to New York dates.

## Checks done

- No duplicate dates and no zero or negative values in any file.
- VOLI, SDEX and TDEX have identical dates (3,380 days), all of which are also in `VIX.csv`; the longest gap is
  4 calendar days (holiday weekends).
- The 2026-11-27 values reproduce the TradingView chart: SDEX/VIX 2.66, TDEX/SDEX 0.31, SDEX/VOLI 3.14,
  VOLI IV Rank 42.6 and IV Percentile 90.4% (252-day lookback; percentile = share of the prior 252 days below today).

## Loading

```python
import pandas as pd

def load_vol(sym):
    return pd.read_csv(f"research/data/vol_indexes/{sym}.csv", parse_dates=["date"], index_col="date")

vol = pd.concat({s: load_vol(s)["close"] for s in ["VIX", "VIX3M", "VOLI", "SDEX", "TDEX"]}, axis=1)
vol["SDEX/VIX"] = vol.SDEX / vol.VIX
```

**Timing:** these are end-of-day values. A signal from day *t*'s close can only be traded from day *t*'s close
or later (e.g. the next session's open), never earlier on day *t*.
