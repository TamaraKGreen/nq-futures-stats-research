# Volatility and breadth indexes (daily)

Daily open/high/low/close for the S&P 500 and Nasdaq-100 volatility indexes behind the "fear gauge" chart, plus
market breadth (% of index members above a moving average).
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

### Breadth (% of index members above a moving average)

All exported from TradingView (`INDEX:<SYMBOL>`, daily bars). Values are 0-100.

| File | % of members above their... | Index | Coverage |
|---|---|---|---|
| `S5FD.csv` | 5-day average | S&P 500 | 2017-01-03 → 2026-11-27 |
| `S5TW.csv` | 20-day average | S&P 500 | 2007-12-17 → 2026-11-27 |
| `S5FI.csv` | 50-day average | S&P 500 | 2010-01-21 → 2026-11-27 |
| `S5OH.csv` | 100-day average | S&P 500 | 2009-05-18 → 2026-11-27 |
| `S5TH.csv` | 200-day average | S&P 500 | 2007-03-23 → 2026-11-27 |
| `NDFD.csv` | 5-day average | Nasdaq-100 | 2017-01-03 → 2026-11-27 |
| `NDFI.csv` | 50-day average | Nasdaq-100 | 2006-12-29 → 2026-11-27 (10 days missing in Oct 2008) |

TradingView's history for the 5-day series (S5FD, NDFD) starts in 2017, so breadth-thrust studies cover 2017 on.

## Where the files came from

- **Cboe files**: `https://cdn.cboe.com/api/global/us_indices/daily_prices/<SYMBOL>_History.csv` (redirects to
  `cdn-api.cboe.com`). Free, full history. Re-download to update.
- **Nations files** (VOLI, SDEX, TDEX): Cboe does not host them, and the Nations Indexes site requires a paid
  membership for history. These were exported from TradingView (chart menu → Export chart data, daily bars).
  TradingView timestamps (Unix seconds at the 09:30 New York open) were converted to New York dates.
- **Breadth files**: TradingView exports, converted the same way. TradingView had added bars on market-closed days
  (e.g. Good Friday, 2018-12-05) that just repeat the previous value; those rows were removed, so every breadth
  row is an NYSE trading day.

## Checks done

- **Holiday rows in Cboe files (left as published):** `VIX.csv` has 35 rows on days the NYSE was closed (one in
  2004, the rest since 2022, when Cboe began publishing VIX on some holidays from overnight options trading) and
  `VXN.csv` has 2 (2021-04-02, 2021-12-24). They are real Cboe values but not regular trading days: filter to the
  NYSE calendar (e.g. `pandas_market_calendars`) before lining these files up with each other or with futures.

- No duplicate dates and no zero or negative values in any file.
- VOLI, SDEX and TDEX have identical dates (3,380 days), all of which are also in `VIX.csv`; the longest gap is
  4 calendar days (holiday weekends).
- The 2026-11-27 values reproduce the TradingView chart: SDEX/VIX 2.66, TDEX/SDEX 0.31, SDEX/VOLI 3.14,
  VOLI IV Rank 42.6 and IV Percentile 90.4% (252-day lookback; percentile = share of the prior 252 days below today).

## Loading

```python
import pandas as pd

def load_vol(sym):
    return pd.read_csv(f"Vix and Volatility study/data/vol_indexes/{sym}.csv", parse_dates=["date"], index_col="date")

vol = pd.concat({s: load_vol(s)["close"] for s in ["VIX", "VIX3M", "VOLI", "SDEX", "TDEX"]}, axis=1)
vol["SDEX/VIX"] = vol.SDEX / vol.VIX
```

**Timing:** these are end-of-day values. A signal from day *t*'s close can only be traded from day *t*'s close
or later (e.g. the next session's open), never earlier on day *t*.
