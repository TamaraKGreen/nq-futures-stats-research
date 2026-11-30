# VIX futures (VX) daily settlements

`vx_settlements.csv.gz`: one row per contract per trading day, **2004-03-26 → 2026-11-27**, 271 monthly contracts.

| Column | Meaning |
|---|---|
| `date` | trading day |
| `contract` | Cboe label, e.g. `Z (Dec 2026)` |
| `expiry` | final settlement date; the contract trades on dates before it |
| `settle` | daily settlement price (VIX points) |
| `volume`, `open_interest` | as published |

Source: Cboe, free. Current contracts (2013 on):
`https://www.cboe.com/us/futures/market_statistics/historical_data/product/list/VX/` lists them, each at
`https://cdn.cboe.com/<path>` (`.../VX/VX_<expiry>.csv`). Older contracts (2004-2012):
`https://cdn.cboe.com/resources/futures/archive/volume-and-price/CFE_<month code><YY>_VX.csv`.
Download both into `<raw>/new/<expiry>.csv` and `<raw>/arch/<M><YY>.csv`, then
`python3 "Vix and Volatility study/data/vix_futures/build_vx.py" <raw>`.

Cleaning (in `build_vx.py`): zero settles (listed, untraded) dropped; **before 2007-03-26 VX was quoted on 10× VIX,
those settles are divided by 10** (after that, the front contract runs 1.00-1.07× VIX in every year); a few 2004-05
rows with a trailing comma are read correctly. Late Nov-Dec 2012 has only one listed contract on 19 days, so VX2 is
missing there. Weekly VX contracts are not included.
