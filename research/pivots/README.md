# Floor and Camarilla pivots: daily and weekly, NQ / ES / GC

```bash
python3 research/scripts/build_15y.py        # 1-minute NQ / ES / GC to 2026-12-09 (~30 s, once)
python3 research/pivots/validate_prior.py    # checks of the earlier pivot work (~1 min)
python3 research/pivots/events.py            # one row per period x level (~1 min, not committed)
python3 research/pivots/analysis.py          # tables -> results/*.csv and results/summary.txt
```

Data: 1-minute NQ 2010-06 / ES 2011-12 / GC 2013-08 to 2026-12-09 (topped up from NinjaTrader in Dec 2026, see
`DATA.md`). Day = futures day 18:00-17:00 ET; week = Sunday 18:00 - Friday 17:00. Levels come from the prior
day / week, as TradingView draws them. Periods that straddle a contract roll are dropped (levels from the old
contract, prices from the new), as are holiday sessions (< 1,000 bars). Fit period (dev) = to 2022, check period
(oot) = 2023-01 to 2026-12. Code: `core.py` (periods, rolls, formulas), `events.py`, `analysis.py`.

## 1. Checks of the earlier work

### The floor pivot notebook / the Daily Floor Pivots indicator's tables

`research/prior_work/notebooks/HODLOD_IB_Time_Based_Ranges__Session_Analysis_6.ipynb`, whose output is typed
into the indicator's two tables. Rebuilt in `validate_prior.py`; results in `results/validate_notebook.csv`.

- **Reproduced.** Run as written, we get 2,484 days (notebook 2,482) and touch / RTH-close-beyond rates within
  0.2 points of every printed number (e.g. PP 57.4% vs 57.5%, R1 38.7% / 24.4% vs 38.9% / 24.5%).
- **Mondays are missing.** The notebook groups bars by `(time - 7h).normalize()`, so each Sunday evening becomes
  its own "day" with no 18:00-17:00 window; every Monday then has an empty previous day and is skipped. Only 2 of
  the 2,484 days are Mondays. Mondays differ: NQ PP is touched in RTH on 49.9% of Mondays vs 55.8% of all days.
- **Roll days are not handled.** Four times a year the levels come from the expiring contract and the prices from
  the new one (NQ roll gaps are 0.3-1%, i.e. a large part of a day's range).
- **"Continue" and "Reject" are not reactions.** After the first touch of a resistance, "continued" = any later high
  (including the touch bar's own) > level + 0.1%; "rejected" = any later low < level - 0.3%. Both can be true, the
  thresholds differ by 3x, and neither is compared with what an arbitrary price would do. They measure the rest of
  the day's range, which is why both look high (77-88% / 36-62%).
- **The tables are fixed numbers.** The indicator shows NQ 2013-2025 RTH statistics (header "2482 Days") on every
  chart, whatever the symbol or date. R4 / R5 in the indicator are R3 + range and R4 + range; TradingView's
  'Traditional' R4 is R3 + (PP - L), lower.

Corrected numbers (Mondays included, roll days and holidays out, to 2026-12-09; RTH 09:30-16:00 for all three,
which for gold is not its main session):

| RTH touch % / RTH close beyond % | S3 | S2 | S1 | PP | R1 | R2 | R3 |
|---|---|---|---|---|---|---|---|
| NQ, 4,002 days | 7.3 / 3.3 | 16.0 / 8.3 | 34.2 / 18.6 | 55.8 | 38.7 / 24.6 | 15.3 / 9.6 | 4.3 / 2.5 |
| ES, 3,703 days | 7.3 / 3.3 | 16.2 / 7.9 | 34.0 / 18.9 | 54.4 | 37.9 / 25.4 | 14.1 / 8.9 | 4.1 / 2.3 |
| GC, 3,063 days | 5.7 / 3.9 | 11.8 / 8.5 | 25.1 / 20.2 | 41.6 | 26.6 / 21.0 | 12.8 / 9.7 | 6.1 / 3.9 |

### The Volatility Adjusted Pivots study (`Vix and Volatility study/vol_signals/pivots_study.py`)

Formulas, timing (levels and volatility as of the prior close) and the distance-matched placebo are correct.
Rebuilt independently from the 1-minute data (`results/validate_vol_pivots.csv`): raw Floor and Camarilla touch
rates agree within 0.7 points and hold rates within 1.7 points for every level on NQ and ES (the differences come
from its NYSE-days-only, back-adjusted daily bars). Its conclusion stands and extends to gold and to weekly levels
(below). Its one positive result, the prior close on NQ holding more than a level at the same distance (+3.7 points,
z 4.6, in implied-move units), comes out weaker here in prior-range units: +1.5 points, z 1.8 (dev +0.9, oot +3.4).

## 2. New: do floor / Camarilla levels do anything, daily or weekly?

Three tests, each against levels that are **not** pivots:

1. **Touch and hold vs distance** (`touch_hold.csv`): is a pivot reached, and does the period close back on the
   open's side of it, more often than a level at the same distance from the open?
2. **Reaction after the first touch** (`reaction.csv`, `reaction_pooled.csv`): from the bar after the first touch,
   does price move 0.10 (or 0.25) prior ranges back toward the open before it moves the same distance through?
   Compared with touches of **placebo grids** (every pivot moved 25 / 50 / 61.8 / 75% of the way to the next one,
   which is also where the indicator's inter-pivot golden zones sit) at the same distance from the open.
   Also: does price reach the next pivot back before the next pivot out, vs a random walk over those distances.
3. **The classic Camarilla plays** (`camarilla.csv`): H3 / L3 fade (back to H2 / L2 before H4 / L4) and H4 / L4
   breakout (on to H5 / L5 before back to H3 / L3).

**No level does anything an arbitrary price at the same distance doesn't.**

- Reversal share after the first touch, all levels pooled, 0.10-range race: daily Floor 50.5% (placebo grids
  50.3-51.4%), daily Camarilla 50.8% (50.4-51.0%), weekly Floor 48.3% (47.7-49.7%), weekly Camarilla 48.6%
  (48.3-49.4%). Same for each market on its own.
- Per level (~150 levels x 3 measures): one passes |z| >= 2 in both dev and oot with the same sign (ES daily R2,
  continuation, on the 0.10 race only, not on the other two measures) - about what chance gives.
- Touch / hold vs distance: no level has |z| >= 3 in both dev and oot.
- The Camarilla H3 fade "wins" 74-77% of the time on daily levels, but a random walk wins 75%: the target (H2) is a
  third of the distance of the stop (H4). Expectancy about 0. On weekly levels it does slightly worse than chance
  (ES 69.7%, NQ 70.6%). The H4 / L4 breakout beats chance by about 2 points on daily levels in all three markets,
  but placebo levels at the same distance beat it by 2.7: far levels are only reached on trending days, and that
  momentum belongs to the day, not the level. 97% of days and weeks open inside L3-H3.
- Confluence: daily levels within 0.10 day-ranges of a weekly floor / Camarilla level react no differently from
  daily levels that are not (e.g. NQ floor 47.8% vs 49.9%, placebo 48.9% vs 49.0%).
- When the touch happens (overnight vs 09:30-16:00) changes nothing either: differences flip sign between dev and
  oot.

## 3. New: when the levels are reached (descriptive)

These are distance statistics, not edges, but they are what the levels are useful for: where the day / week is
likely to trade. `timing_day.csv` (share of first touches per hour and session, P(touched later | not touched by
20:00 / 03:00 / 08:00 / 09:30 / 12:00 / 14:00 / 16:00)), `timing_week.csv` (weekday of first touch, P(touched later |
not touched by each day's close)).

Daily, NQ (ES similar; GC is reached earlier, most of its range forms before the NY afternoon):

| level | touched | 18-03 | 03-08 | 08-09:30 | 09:30-12 | 12-16 | untouched at 09:30 -> touched later | at 12:00 |
|---|---|---|---|---|---|---|---|---|
| PP | 74% | 55% | 15% | 6% | 17% | 6% | 40% | 17% |
| R1 / S1 | 47% / 41% | 17% / 21% | 18% / 19% | 12% / 8% | 34% / 33% | 16% / 17% | 32% / 27% | 14% / 12% |
| R2 / S2 | 17% / 18% | 6% / 10% | 8% / 13% | 8% / 8% | 42% / 40% | 30% / 26% | 14% / 13% | 7% / 6% |
| Cam H3 / L3 | 68% / 63% | 35% / 36% | 23% / 21% | 9% / 7% | 24% / 26% | 8% / 10% | 41% / 38% | 17% / 15% |
| Cam H4 / L4 | 39% / 38% | 12% / 17% | 16% / 17% | 12% / 8% | 38% / 37% | 19% / 18% | 28% / 26% | 13% / 11% |

(session columns = share of the first touches that happen in that window)

Weekly, NQ (ES / GC within a few points):

| level | touched in week | first touch on Monday | by Mon close | untouched at Mon close -> later | at Wed close |
|---|---|---|---|---|---|
| PP | 73% | 60% | 43% | 52% | 22% |
| R1 / S1 | 53% / 41% | 19% / 31% | 10% / 13% | 47% / 32% | 24% / 15% |
| R2 / S2 | 17% / 18% | 5% / 12% | 1% / 2% | 16% / 16% | 9% / 9% |
| Cam H3 / L3 | 71% / 64% | 43% / 46% | 31% / 29% | 59% / 49% | 27% / 20% |
| Cam H4 / L4 | 42% / 39% | 12% / 27% | 5% / 10% | 39% / 32% | 21% / 16% |

The upside / downside asymmetry (R1 47% vs S1 41% daily, 53% vs 41% weekly on NQ) is the market's upward drift.
