# Range size: descriptive statistics, NQ / ES / GC, 15 years

Script: [`research/ranges/descriptive.py`](../../ranges/descriptive.py) (run from the repo root after
`python3 research/scripts/build_15y.py`; ~30 s). Every table below comes from a CSV in this folder.

## Setup

| | |
|---|---|
| Data | 15-year 1-minute data: NQ 2010-06 → 2026-11-24, ES 2011-12 → 2026-07-31, GC 2013-07 → 2026-07-31 |
| Sessions kept | Mon-Fri trading dates with ≥ 85% of that symbol-year's usual bar count (drops holidays, early closes, outages). NQ 4,067, ES 3,635, GC 3,020 |
| Timeframes (ET) | **daily** 18:00-16:59 · **asia** 18:00-01:59 · **london** 02:00-07:59 · **overnight** 18:00 → RTH open · **rth** 09:30-15:59 (GC: COMEX 08:20-13:29) · **4h** blocks from 18:00 (18, 22, 02, 06, 10, 14 - the last is 3 h) · **1h / 30m / 15m** clock bars |
| Units | **pct** = range / open × 100 (comparable across years and symbols) · **pts** = points, last 12 months of each file only · **rel** = range ÷ median of the previous 20 ranges of the *same* slot (prior data only), so time-of-day and the volatility regime are removed |

Rolls are at the session boundary, so within-bar ranges are not affected by the unadjusted continuous series.
"Last 12 months" means up to Nov 2026 for NQ and Jul 2026 for ES / GC.

---

## 1. Shape of the distribution (`distribution.csv`)

**Ranges are close to log-normal.** In % terms they're strongly right-skewed (skew 3-6, excess kurtosis 15-100),
but the *log* of the range has skew 0.0-0.7 and excess kurtosis near 0-1. So the mean overstates a typical
range by 17-43%: use medians and percentiles, and think in multiples ("2× normal"), not in points added.

| | NQ daily | ES daily | GC daily | NQ RTH | NQ 1h | NQ 15m |
|---|---|---|---|---|---|---|
| median % | 1.50 | 1.10 | 1.29 | 1.19 | 0.23 | 0.11 |
| p10 - p90 % | 0.75 - 3.04 | 0.56 - 2.38 | 0.74 - 2.46 | 0.61 - 2.47 | 0.08 - 0.65 | 0.04 - 0.32 |
| p99 ÷ median | 3.9 | 4.4 | 3.9 | 3.9 | 6.4 | 6.9 |
| mean ÷ median | 1.18 | 1.23 | 1.17 | 1.19 | 1.39 | 1.43 |
| log skew / log exkurt | 0.19 / 0.04 | 0.32 / 0.27 | 0.46 / 0.63 | 0.22 / 0.01 | 0.08 / -0.17 | 0.01 / -0.01 |

**The shorter the bar, the wider the spread** (p90/p10: daily ~4, 15m ~7.5-8.6), because short bars mix quiet
and busy clock times. Once the time of day and the regime are removed ("rel"), every timeframe looks alike:

| rel range (vs prior-20 median, same slot) | p5 | p25 | p75 | p95 | p99 | ≥ 2× | ≥ 3× | ≤ 0.5× |
|---|---|---|---|---|---|---|---|---|
| NQ daily | 0.49 | 0.74 | 1.36 | 2.19 | 3.14 | 7.2% | 1.3% | 5.5% |
| NQ RTH | 0.50 | 0.73 | 1.35 | 2.20 | 3.17 | 7.1% | 1.4% | 5.0% |
| NQ 1h | 0.47 | 0.72 | 1.41 | 2.58 | 4.41 | 10.3% | 3.2% | 6.9% |
| NQ 15m | 0.44 | 0.71 | 1.43 | 2.64 | 4.57 | 10.8% | 3.4% | 8.3% |
| ES daily | 0.48 | 0.73 | 1.37 | 2.29 | 3.49 | 8.1% | 1.8% | 6.2% |
| GC daily | 0.54 | 0.76 | 1.32 | 2.06 | 3.13 | 6.0% | 1.3% | 3.2% |

Rule of thumb: half of all ranges fall within 0.72-1.40× their recent normal; about 1 day in 14 is ≥ 2× normal,
and about 1 hourly or 15-minute bar in 10.

**Points, last 12 months** (median, with p10-p90):

| | NQ | ES | GC |
|---|---|---|---|
| daily | 487 (288-949) | 79.5 (44-143) | 89 (48-181) |
| asia | 200 (102-419) | 29.0 (14-61) | 52 (22-106) |
| london | 180 (99-334) | 26.5 (15-58) | 35 (19-77) |
| rth | 370 (215-643) | 60.5 (35-114) | 53 (27-100) |
| 4h | 179 (79-381) | 27.5 (12-62) | 33 (15-76) |
| 1h | 81 (36-190) | 12.8 (5-32) | 16 (7-38) |
| 30m | 55 (25-134) | 8.8 (4-22) | 11 (5-27) |
| 15m | 39 (17-94) | 6.0 (2.5-16) | 7.7 (3-19) |

## 2. Time of day (`time_of_day.csv`)

Median 1-hour range, % of price (share of the day's range in brackets):

| hour | NQ | ES | GC |
|---|---|---|---|
| 18:00 | 0.16 (12%) | 0.13 (13%) | 0.15 (12%) |
| 20:00-21:00 | 0.16-0.17 | 0.13-0.14 | **0.20-0.22** (Shanghai / Tokyo) |
| 23:00-00:00 (quietest) | 0.11 (8%) | 0.09 (8-9%) | 0.14 (11%) |
| 03:00 (London open) | 0.26 (17%) | 0.21 (19%) | 0.26 (20%) |
| 08:00 | 0.27 (18%) | 0.22 (20%) | **0.42 (33%)** (8:20 COMEX open, 8:30 data) |
| 09:00 | **0.56 (39%)** | 0.37 (35%) | 0.44 (34%) |
| 10:00 | **0.56 (38%)** | **0.40 (36%)** | 0.41 (32%) |
| 11:00 | 0.43 | 0.31 | 0.30 |
| 12:00-14:00 | 0.34-0.35 | 0.26-0.27 | 0.18-0.23 |
| 15:00 | 0.38 | 0.32 | 0.18 |
| 16:00 | 0.20 | 0.16 | 0.13 |

- The 09:30 15-minute bar is the biggest of the day for all three (NQ median 140 pts over the last year, p90 228).
  For NQ the next six biggest 15m bars are 09:45 to 11:00. For ES the 15:45 bar comes 4th. For GC the 08:15 and
  08:30 bars rank in the top 6.
- The biggest 4h block is 10:00-14:00 for NQ and ES, and 06:00-10:00 for GC. The 22:00-02:00 block is the quietest
  for all three.
- In the last 12 months, gold's Asia session (median 52 pts) has been *wider* than its London (35) and as wide as
  its COMEX session (53). Over the full sample it's the other way round, so this is a recent shift (see §4).

## 3. Weekday and month (`weekday.csv`, `month.csv`)

Median rel range by weekday (1.00 = normal for that session):

| | Mon | Tue | Wed | Thu | Fri |
|---|---|---|---|---|---|
| NQ asia | **1.19** | 0.89 | 0.90 | 1.00 | 0.94 |
| NQ london | 0.99 | 1.00 | 0.95 | **1.06** | 0.94 |
| NQ rth | **0.94** | 0.97 | 1.01 | **1.03** | 1.00 |
| NQ daily | 0.99 | 0.97 | 0.97 | **1.04** | 0.99 |
| ES rth | **0.89** | 0.97 | 1.03 | 1.05 | 0.99 |
| GC rth | **0.87** | 0.98 | 0.95 | 1.07 | **1.08** |

- **Monday's Asia session (Sunday evening) is ~15-19% wider than normal** for all three, with weekend news
  absorbed there. Then **Monday RTH is the quietest RTH of the week** (NQ 0.94, ES 0.89, GC 0.87).
- Thursday is the widest day for NQ and ES. Gold's RTH is widest on Thursday and Friday (jobs report, claims).
- The weekday effects are only 5-15%, small next to the regime effects below. By month, January runs 3-9% above
  normal and November ~7% below. The other months are within about ±5%.

## 4. Long-term changes (`yearly.csv`)

Median daily range:

| year | NQ pts | NQ % | ES pts | ES % | GC pts | GC % |
|---|---|---|---|---|---|---|
| 2013 | 32 | 1.06 | 15 | 0.89 | 22 | 1.66 |
| 2017 | 47 | **0.83** | 15 | **0.58** | 12 | 0.99 |
| 2020 | 230 | 2.21 | 56 | 1.76 | 29 | 1.60 |
| 2022 | 343 | **2.75** | 84 | **2.07** | 24 | 1.37 |
| 2024 | 271 | 1.45 | 55 | 1.04 | 31 | 1.27 |
| 2025 | 361 | 1.59 | 75 | 1.20 | 53 | 1.58 |
| 2026 | 504 | 1.82 | 87 | 1.23 | 108 | **2.37** |

- **In points, NQ's daily range is ~15× what it was in 2013, but in % terms there is no trend.** It swings between
  0.8% (2017) and 2.75% (2022) with the regime. Fixed point thresholds from old studies don't carry forward;
  % or ATR-normalised ones do.
- **Gold is at a 13-year high in % range in 2026** (2.37% vs 1.0-1.7% before). Its Asia session has more than
  doubled in % (0.4-0.6% in 2013-2024 → 1.32%), which is why Asia now rivals COMEX hours.
- NQ's daily range runs 1.2-1.5× ES's in % (higher beta).

## 5. Volatility regime (`regime_vix.csv`, `regime_realised.csv`, `regime_fit.csv`)

Median daily range (%) by the **prior day's VIX close**:

| VIX | < 13 | 13-16 | 16-20 | 20-25 | 25-30 | 30+ |
|---|---|---|---|---|---|---|
| NQ daily | 0.90 | 1.20 | 1.58 | 1.99 | 2.64 | 3.14 |
| ES daily | 0.65 | 0.90 | 1.21 | 1.60 | 2.13 | 3.18 |
| GC daily | 1.05 | 1.22 | 1.39 | 1.39 | 1.42 | 1.93 |
| NQ RTH | 0.73 | 0.97 | 1.25 | 1.60 | 2.00 | 2.55 |

- **The regime explains far more than any calendar effect.** NQ/ES ranges roughly triple to quintuple from
  VIX < 13 to VIX 30+. Log range vs log implied move (VXN for NQ, VIX for ES) correlates 0.67-0.74. That's
  better than the trailing 20-day realised range (0.55-0.62), so implied volatility is the better forecast of
  tomorrow's range.
- Range ÷ implied 1-day σ (index/√252): median daily NQ 1.16, ES 1.04. RTH alone is 0.93 / 0.82. Overnight is
  0.6, and Asia or London alone ~0.35-0.40.
- The ratio rises with VIX (ES daily 0.88 → 1.45), so in stress the range runs *above* what VIX implies.
- **Gold barely responds to VIX** (correlation 0.31-0.39). Use gold's own realised range, or GVZ, which isn't in
  the repo. Gold's own trailing 20-day range correlates 0.43-0.55.
- Mean reversion: in the top quintile of trailing realised range, the day's range comes in ~4-7% *below*
  that trailing level. In the bottom quintile it comes in ~3-6% above. It drifts back toward normal, but slowly.

## 6. Persistence (`persistence_*.csv`)

Autocorrelation of the log range:

| | lag 1 | lag 5 | lag 20 | lag 60 | lag 250 |
|---|---|---|---|---|---|
| NQ daily, raw | 0.60 | 0.47 | 0.32 | 0.16 | 0.01 |
| NQ daily, rel (regime removed) | 0.37 | 0.15 | -0.08 | -0.02 | -0.01 |
| ES daily, raw | 0.63 | 0.49 | 0.31 | 0.15 | -0.04 |
| GC daily, raw | 0.39 | 0.36 | 0.28 | 0.16 | 0.08 |
| GC RTH, raw | 0.26 | 0.29 | 0.23 | 0.12 | 0.07 |

- **Wide follows wide, strongly, for NQ and ES.** The memory decays over ~1-3 months and is gone by a year.
  Even after removing the slow regime, there's a clear 1-5 day echo.
- Gold has weaker day-to-day memory but a flatter, longer tail.
- Daily rel-range quintile, today → tomorrow: NQ 32% stay in the bottom quintile and 38% stay in the top,
  against 20% by chance. ES: 37% / 42%. GC: 22% / 29%.
- After a day **≥ 2.2× normal**, tomorrow's median is still **1.7× (NQ), 1.8× (ES), 1.5× (GC)** that same
  baseline, and 87-90% of NQ/ES next days are above normal. After a quiet day (< 0.6×), tomorrow is 0.7-0.8×
  normal for NQ/ES, but gold snaps straight back to ~1.0×.
- Intraday (time of day and year removed): adjacent bars correlate 0.53-0.63 for NQ/ES (0.38-0.51 GC). The same
  clock slot one day later correlates ~0.40-0.46, and five days later ~0.27-0.31.

## 7. How the sessions relate (`sessions_*.csv`)

**Typical sizes:** NQ's RTH range is a median 84% of the full-day range and 1.4× the overnight range, and it's
bigger than the overnight range on 77% of days (ES 73%). Gold is different: RTH and overnight are the same size
(ratio 1.00, RTH bigger on 50% of days), and RTH is only 70% of the day. London is 1.1× Asia for NQ and gold, and
1.2× for ES.

**Where the day's high and low print** (% of days):

| | asia | london | 08:00-RTH | RTH | after RTH |
|---|---|---|---|---|---|
| NQ high / low | 17 / 25 | 12 / 12 | 6 / 5 | 52 / 51 | 14 / 8 |
| ES high / low | 18 / 26 | 14 / 14 | 6 / 5 | 50 / 48 | 12 / 8 |
| GC high / low | 30 / 32 | 17 / 16 | 2 / 2 | 36 / 37 | 16 / 14 |

Both extremes fall inside RTH on 20% of NQ days (ES 17%, GC 8%). The low comes in Asia more often than the high
for NQ/ES (25% vs 17%), and the high after 16:00 more often than the low (14% vs 8%), which fits the long-run
upward drift. Both patterns are stable year by year.

**Overnight → RTH** (rel ranges, so regime removed; all known by 09:30):

| overnight rel-range quintile | 1 (quiet) | 2 | 3 | 4 | 5 (busy) |
|---|---|---|---|---|---|
| NQ RTH median rel | 0.76 | 0.91 | 0.99 | 1.07 | **1.29** |
| NQ P(RTH > normal) | 26% | 41% | 49% | 57% | **74%** |
| NQ P(RTH > 1.5× normal) | 6% | 13% | 14% | 23% | **37%** |
| ES P(RTH > normal) | 25% | 39% | 47% | 56% | **77%** |
| GC P(RTH > normal) | 41% | 45% | 48% | 51% | 64% |

Correlation of log ranges, regime removed: overnight vs RTH 0.43 (NQ), 0.47 (ES), 0.23 (GC). London alone carries
nearly all of that (0.40 NQ) and Asia slightly less (0.37). With the regime left in, the correlations are 0.56-0.65
for NQ and ES, because a high-vol day is high-vol in every session. For NQ and ES, a quiet overnight is a decent
sign of a quieter RTH, and a busy overnight of a busier one. For gold the overnight tells you much less.

---

## Caveats

- Descriptive, in-sample statistics over the whole period. No dev/OOT split, because nothing here is a trading
  rule. The conditional tables (§5-7) are the ones to re-check out of time before relying on them.
- NQ 2020-2026 comes partly from the research dataset (`src = nt` after 2025-03-14). ES and GC end 2026-07-31.
- "rel" needs 20 prior ranges of the same slot, so the first 20 sessions of each series have no rel value.
- GC 15m/1h rel kurtosis is huge (hundreds to thousands) because a few quiet slots have near-one-tick trailing
  medians. The log-rel figures are the robust ones.
- VIX/VXN closes are 16:15 ET, matched to the *prior* calendar date of each 18:00-anchored session, so they're
  known before that session starts.
