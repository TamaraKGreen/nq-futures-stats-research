# Lorentzian Classification feature search: research plan (pre-registration)

*Written 20 Dec 2026, before any test was run. Splits, target, scoring, stages and pass criteria are fixed here so
the results can't steer the design. Changes after testing starts are logged at the bottom with a date and reason.*

**Question.** The Lorentzian Classification indicator (`Pinescript-indicators-/Systems, oscillators and regime/ML
Lorentzian Classification Extended.txt`) votes with the 8 nearest past bars in a space of indicator readings. Its
default features are four momentum oscillators plus ADX. Which **families** of features (momentum, trend,
volatility, volume, location), and which members of each, give the classifier a real edge on NQ 1h?

This study does **not** use the indicator's own training label, which mostly reflects the move that already
happened (see the explainer findings: ~76-79% agreement with the past 4 bars, ~50% with the next 4). It uses a
forward, trade-like target instead (section 3). A winner here is a recommendation for the indicator **with a
forward label**.

---

## 1. Data and splits

| Sample | Period | Order flow | Use |
|---|---|---|---|
| **Select** | 2020-01-02 → 2023-12-31 (NQ research dataset, back-adjusted) | yes | all ranking and choices |
| **Confirm** | 2024-01-01 → 2025-07-09 (rest of Dev) | yes | check the shortlist, run once per stage |
| **OOT** | 2025-07-10 → 2026-11-24 | yes | final check, **once**, on the frozen winners |
| **Lockbox** | NQ 2012-01-01 → 2019-12-31 (15-year file, raw front-month) | no | final check, **once**, after OOT; order-flow features dropped |
| Cross-market | ES and GC, 2012-01-01 → 2023-12-31 | no | robustness of the frozen winners, after OOT |

- Bars: **1 hour**, clock-aligned, 18:00-ET sessions (`build_15y.resample` logic), all hours (Globex), partial
  sessions dropped.
- Indicators and features are computed on the full continuous series so every sample starts warm; a bar's
  features use only bars up to and including it.

## 2. The classifier (fixed for the whole search)

- k-nearest neighbours, **k = 8**, true nearest (exhaustive search), **Lorentzian distance** Σ ln(1 + |Δ|).
- Candidate pool for bar t: the **2,000** bars ending 24 bars before t (bars whose target is already resolved).
  This matches the indicator's Max Bars Back and never uses an unresolved label.
- Neighbour labels: +1 / −1 / 0 from the target in section 3; vote v = Σ labels ∈ [−8, 8].
- Every feature is scaled to 0-1. Fixed-range oscillators (RSI, Stochastic, Williams %R, MFI, Aroon, range
  position, session phase, CMF) are rescaled by their known range. Unbounded features use a **rolling 100-bar
  min-max**, the same transform as the indicator's custom-source *Normalize*, so a winner can be rebuilt in Pine.

## 3. Target and trades

- Entry at the **close** of the signal bar. R = ATR(14, Wilder) of 1h bars at that bar.
- Barriers: **+1 R and −1 R**, time limit **24 bars**. If both barriers fall inside one bar, the trade counts as a
  loss (stop first). On time-out the trade is marked to the close of bar 24.
- Label: +1 if the up barrier is hit first, −1 if the down barrier is hit first, 0 if neither or both in one bar.
- Signal: trade in the direction of the vote when **|v| ≥ 4** (at least 6 of 8 neighbours agree).
- Trades are **sequential**: no new trade while one is open (one position at a time).
- Cost: **1.0 NQ point per round trip** (commission + 1 tick slippage per side, rounded up), charged in R.

## 4. Scoring

- **Primary score:** mean net R per trade on Select.
- **Edge over drift:** mean net R minus the mean R of the same trades with random direction at the same long/short
  ratio (p_long · mean long R + (1 − p_long) · mean short R at those bars). NQ drifts up, so a model that is mostly
  long can look good without choosing direction well. The **edge over drift** must be positive to count.
- Also reported: number of trades, hit rate, long and short results separately, results per year.

## 5. Candidate features (29)

| Family | Features |
|---|---|
| Momentum | RSI 14, RSI 9, Stochastic %K 14 (3), CCI 20, WaveTrend (10, 11), ROC 10, Williams %R 14, MACD histogram (12, 26, 9) |
| Trend | ADX 14, EMA 50 slope (5 bars, in ATR), distance from EMA 200 (ATR), Aroon oscillator 25, EMA 20 − EMA 50 (ATR) |
| Volatility | ATR 14 % of price, Bollinger width 20, realised volatility 20, bar range ÷ ATR 14, ATR 14 ÷ ATR 100 |
| Volume | Relative volume (vs same hour, 20 sessions), MFI 14, CMF 20, OBV slope 10, order-flow delta ratio 24 (Σ delta ÷ Σ volume), distance from session VWAP (ATR) |
| Location | Position in 24-bar range, position in 120-bar range, distance from session open (ATR), session range used (÷ 20-session ADR), session phase (hour of the 18:00 session) |

## 6. Stages

1. **Single features.** Each of the 29 alone. Shows which carry anything.
2. **Redundancy.** Spearman correlation on Select; of any pair above 0.85, keep the one with the better stage-1
   score.
3. **Family combinations.** The best 2 survivors per family (by stage-1 score) plus "none": every combination
   of 1-5 families with one representative each (3⁵ − 1 = 242 sets). Also the indicator's default set (RSI 14,
   WaveTrend, CCI 20, ADX 14, RSI 9) as the reference.
4. **Shortlist** = top 5 sets by Select primary score with positive edge over drift. Each is checked on Confirm,
   and for **stability**: every feature length changed by ±30% (score must stay above zero for most variants), and
   distance swapped to Manhattan and Euclidean (does Lorentzian matter?).
5. **Luck check.** The whole stage-3 search is rerun on Select with the target series circularly shifted against
   the features by random offsets (≥ 1,000 bars, 20 shifts). This keeps each series' own structure but breaks any
   link. A real winner's Select score must beat the **best** set found in at least 19 of 20 shifted searches.

## 7. Pass criteria for a recommended feature set

1. Select: primary score > 0 and edge over drift > 0.
2. Confirm: primary score > 0 and edge over drift > 0.
3. Luck check passed (section 6.5).
4. Stable under the ±30% length changes.
5. OOT (once): primary score > 0. Lockbox (once, no order flow): primary score > 0 with costs scaled to the same
   fraction of ATR as Select (volatility was far lower in 2012-19).

If nothing passes, the answer is that none of these families gives the classifier a tradable edge on NQ 1h, and
the default set is reported against the same standard.

## 8. Second timeframe

5-minute bars, RTH only, run **only** for the frozen winners, with the same rules scaled (time limit 24 bars).

---

## Change log

- **20 Dec 2026, before stage 3 was run.** Stage 2 rule made precise: features are taken in order of stage-1
  score and one is dropped only if it correlates above 0.85 with a feature **already kept**. The first
  implementation dropped the weaker of every high pair independently, which removed WaveTrend because of RSI 9
  even though RSI 9 was itself removed. Stage 1 results were known at this point (no single feature had a positive
  mean R); stage 3 results were not.
- **20 Dec 2026, after the 1h stage 3 and before any lower-timeframe run.** The user asked for 1, 2, 5 and 15
  minute bars. Section 8 is replaced by: stages 1-3 run on each of those bar sizes with the 1h rules (k = 8, pool
  2,000 bars, ±1 ATR(14), 24-bar limit, |vote| ≥ 4, sequential trades, 1.0 point cost). Indicators and the
  neighbour pool use **all Globex bars**; **entries are limited to RTH bars (09:30-15:59 ET)** and a trade may run
  past 16:00. Gross R (before cost) is reported alongside net R, because 1 point is a large share of a 1-minute
  ATR. Confirm is scored in stage 3 for every set but not used for ranking.
- **20 Dec 2026.** The 1h luck check was stopped before its first shifted search finished, to free the CPU for
  the lower timeframes. Not rerun yet.
- **Exploratory, 1h (outside the plan):** the top 5 sets by Select edge over drift were scored on Confirm (all
  negative, edge negative), and Lorentzian / Manhattan / Euclidean were compared on two sets (differences under
  0.01 R on Select). Results: `results/explore_confirm_top_edge.csv`, `results/explore_distance.csv`.

## Change log: optimiser grid (2026-12-20, written before any OOT run of these settings)
The user asked for an optimiser-style test of the indicator's own settings. New files: lc_replica.py (Python copy of
the free script in rolling-window mode, checked against TradingView: 555 vs 556 and 557 vs 558 trades on 1h
2021-05..2024-06 from the same start date), lc_grid.py, lc_grid_report.py, lc_null.py.
Grid per timeframe (1h, 15min, 5min): 372 feature sets (2-5 of RSI14, RSI9, RSI21, WT10_11, WT6_8, CCI20, CCI14,
ADX20, ADX14) x k in {4, 8, 16, 32} x 288 rule settings (volatility filter on/off; regime off/-0.1/0.1; ADX filter
off/20; EMA200 filter off/on; kernel off/rate/smooth; strict/dynamic exit; stop/target none, 1.5/3 ATR, 2/2 ATR).
Window 2000, kernel 8/8/25/2 fixed. Costs $15 per round trip. Ranked on Select; reported on Confirm.
Null: circularly shift the prediction series (50 random offsets), everything else aligned.

Frozen for a single OOT run (2025-07-10 -> 2026-11-24), per timeframe:
  A. Optimiser pick: highest Select net $ (>= 100 Select trades, >= 30 Confirm trades).
  B. Default settings.
  C. Highest Select + Confirm net $ under the same trade minimums.
  D. The top 100 by Select net $, as a basket (average OOT net $).
Each is reported with its 50-shift null on OOT and against buy-and-hold over OOT. No setting is changed after this.

## Change log: lockbox test of 5min pick C (2026-12-20, written before the lockbox data was loaded)
The user asked for a single run of 5min pick C on the lockbox (NQ 2012-01-01 -> 2019-12-31), which no test has
touched. Frozen setting: ADX20+ADX14, k=4, window 2000, vol filter off, regime 0.1, ADX filter 20, EMA200 off,
kernel smooth (8/8/25/2), strict exit, no stop/target, $15 per round trip, $20 per point, fills at next bar open.
Data: 15-year NQ 1-minute file (raw front-month, not back-adjusted; build_15y.load_15y), sessions with >= 1,200
bars, resampled to 5min inside 18:00-ET sessions. 2011 is included only to warm up indicators and the neighbour
pool; trades are scored on bars from 2012-01-01 to 2019-12-31. Default settings (pick B) are run alongside for
reference only. Null: 100 circular shifts of the prediction series.
Pass = net $ after costs > 0 AND the real result beats >= 95% of the shifted copies. Also reported: profit
factor, trades, net per year, points per trade, and NQ buy-and-hold over the same bars. Caveat known in advance:
raw prices jump at each quarterly roll (~32 rolls); a position held across a roll books that gap. Run once; no
setting is changed afterwards.
