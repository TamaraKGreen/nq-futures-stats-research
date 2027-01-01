# NQ futures stats research

Research on intraday NQ (Nasdaq-100 futures) statistics and strategy ideas, tested **out of time**: every idea is
developed on one period and then checked on a later period it never saw. Includes 1-minute data for NQ, ES and gold
going back to 2010, the code for every study, and the results.

**Where things stand:** [`STATUS.md`](STATUS.md) lists every study with its verdict, every indicator, open threads and a
proposed tidy-up.

**New here? Start with [`DATA.md`](DATA.md)** — it explains every data file, which timezone it's in, and how to
load, combine and resample it. Then open [`examples/quickstart.ipynb`](examples/quickstart.ipynb).

## Quick start

```bash
git clone https://github.com/TamaraKGreen/nq-futures-stats-research.git
cd nq-futures-stats-research
pip install -r requirements.txt
python3 research/scripts/build_15y.py      # one-off, ~30 s: builds the combined 15-year dataset
```

(Windows: use `python` instead of `python3`. No git? Use **Code → Download ZIP** on GitHub.)

```python
from research.scripts.load import load              # NQ 2020-2026 with order flow
from research.scripts.build_15y import load_15y, resample

nq  = load("dev")                # NQ research dataset, development period
all3 = load_15y()                # NQ (2010-), ES (2011-), gold (2013-) 1-minute bars
h1  = resample(load_15y("es"), "1h")
```

Every loader returns timestamps **in New York time, timezone-aware**, whatever the source file used.

## The data at a glance

| Dataset | Symbols | Period | Bars | Extras | Timezone of the raw files |
|---|---|---|---|---|---|
| NQ research dataset | NQ | 2020-01 → 2026-11 | 1 minute | buy/sell volume, delta, trades, contract, roll adjustment, dev/OOT split | New York |
| 15-year dataset | NQ, ES, GC | 2010-06 / 2011-12 / 2013-07 → 2026 | 1 minute | OHLCV only | NQ New York; **ES and GC UTC** |

Details, columns, caveats and how each timezone was verified: [`DATA.md`](DATA.md).

## What's in the repo

| Path | Contents |
|---|---|
| [`DATA.md`](DATA.md) | **Data guide** — files, timezones, loading, combining, resampling, rolls, common mistakes |
| [`examples/`](examples/) | `quickstart.ipynb`: load, check timezones, combine symbols, resample, a first statistic |
| `research/data/` | Market data: NQ research dataset (dev/OOT parquet), original CSVs, NinjaTrader pulls, roll table, 15-year NQ / ES / GC per year. **Not in this repo**: it lives in the private repo `TamaraKGreen/nq-research-data` (see below) |
| `research/scripts/` | `load.py` (NQ research dataset), `build_15y.py` (combine / resample / ticks → bars / CSV export), dataset build scripts |
| `research/ranges/` | 15/30/60-minute time-based ranges: retracements, which side breaks first, continuation entries; `descriptive.py`: range-size statistics for NQ/ES/GC (distribution, time of day, weekday, regime, persistence, sessions) - [results](research/output/range_descriptive/README.md); `break_context/`: breaks, extension (MFE), retracement depth (MAE) and timing by context, with a geometry baseline - [results](research/output/break_context/README.md); `pullback_4h.py`: pullbacks into the prior 4h candle by 20% zone - [results](research/output/pullback_4h/README.md) |
| `research/vwap/` | `vwap_retest.py`: does NQ/ES/GC return to RTH VWAP after 10:00, tested against geometry baselines - [results](research/output/vwap_retest/README.md) |
| `research/stats/` | Hourly stats, 8 AM range, value area / POC / gap opens, first-90-minute bias, Statmap, key levels; session direction and RTH level hits (Session & HTF Key Levels indicator); **session profiles** (Asia / London / NY AM / NY PM: rotation, shapes, sequences, size forecast, out-of-time check) - [summary](research/output/session_profiles_SUMMARY.md) |
| `research/fvg/` | FVG / iFVG as a directional bias |
| `research/pivots/` | Floor and Camarilla pivots, daily and weekly, NQ / ES / GC: checks of the earlier pivot work, placebo-controlled reaction tests, when levels are reached — [README](research/pivots/README.md) |
| `research/volatility/` | VIX family, VOLI, SDEX / TDEX and VIX futures vs NQ / ES: direction, move size, intraday conditions, IB, term structure, stretch measures, volatility-adjusted pivots, StatMap (volatility regime) - [README](research/volatility/README.md) |
| `research/naked_poc/` | Naked session POCs: fill rates vs a random walk, first-touch reaction - [README](research/naked_poc/README.md) |
| `research/delta/` | Session delta from the TradingView 1h footprint; TradingView vs repo volume / delta check - [README](research/delta/README.md) |
| `research/blueprint/` | Pre-registered NQ RTH scalping system: engine, bias layer, entry families, setup × trigger grid (phases 0-2b) - [README](research/blueprint/README.md) |
| `research/strategies/` | ATR breakout and variants, Kuant Gapline ORB (overnight and day-trading versions), Statmap reversion |
| `research/output/` | Results (text) for every study above |
| `research/prior_work/` | Earlier notes, strategy source code, and 31 original Jupyter notebooks in `notebooks/` |
| `oos/` | Out-of-sample scorecard package run on this data; fresh-period checks in `oos/results/` |

Large intermediate files (`research/output/*.parquet`, `oos/cache/`, `research/data/futures_1min_15y.parquet`)
are not committed; the scripts regenerate them.

## Getting the data

The market data isn't in this repo. It lives in the private repo
[`TamaraKGreen/nq-research-data`](https://github.com/TamaraKGreen/nq-research-data) (you need access to it).
Clone it into `research/data/` from the repo root, and every script finds it where it expects:

```bash
git clone https://github.com/TamaraKGreen/nq-research-data research/data
```

The volatility study also uses a few price files built from that data (daily and per-session bars). They're in
the data repo under `derived/`; put them back in place with:

```bash
cp -r research/data/derived/volatility/. research/volatility/
```

Then build the combined 15-year file once: `python3 research/scripts/build_15y.py` (about 30 s).

## Running the original notebooks

The notebooks in `research/prior_work/notebooks/` read files from the author's PC (e.g.
`C:\Users\...\nq_15y_1min.csv`). To run them on this repo's data, write the CSVs in their format and change the
path at the top of each notebook:

```bash
python3 research/scripts/build_15y.py --csv      # writes research/data/{nq,es,gc}_15y_1min_ET.csv
```

These CSVs are in **New York time for every symbol**. (The original ES and GC exports were UTC, so results from
those notebooks on ES/GC intraday windows will differ from the originals.)

## Requirements

Python 3.10+ with pandas, numpy and pyarrow (`pip install -r requirements.txt`). Jupyter and matplotlib for the
notebooks.

## Disclaimer

Research only, not trading advice. Past statistics don't guarantee future results; most of the effects studied here
are small, and several that looked strong in-sample did not hold up out of time (see `research/output/`). Market
data may be subject to the original data vendors' terms; check before redistributing it further.
