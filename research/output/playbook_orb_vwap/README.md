# "AI Trading Playbook" 02 (5-minute ORB) and 03 (VWAP trend) on NQ, ES and GC

Scripts: `research/strategies/playbook_orb_vwap.py` (rules in the header) and `playbook_orb_vwap_check.py` (independent
re-implementation: 0 mismatches on 400 random days per market, both strategies; bootstrap intervals, yearly results).
Full tables: `report.txt`, `summary.csv`. Data to 2026-12-09: NQ from 2010, ES from 2012, GC from 2013.

Cost per side, full-size contract: 1 tick slippage + $2.25 (NQ $7.25, ES $14.75, GC $12.25). Nothing was tuned.
Sharpe is on daily returns at constant 1x notional. GC uses 08:20-13:30 ET.

## Sharpe by period

| | | all years, no cost | all years, 1x cost | all years, 2x cost | source study's years, 1x | after study, 1x | newest 30%, 2x |
|---|---|---|---|---|---|---|---|
| ORB | NQ | 0.85 | **0.45** (95% CI -0.02 to 0.87) | 0.05 | 0.72 | 0.44 | 0.55 |
| ORB | ES | -0.03 | **-0.91** | -1.78 | -0.97 | -0.06 | -0.50 |
| ORB | GC | 0.59 | **0.03** | -0.53 | -0.31 | 0.23 | 0.05 |
| VWAP | NQ | 1.34 | **-2.17** | -4.86 | 0.61 | -0.39 | -0.80 |
| VWAP | ES | 0.47 | **-6.32** | -10.31 | -3.84 | -3.08 | -5.95 |
| VWAP | GC | 0.87 | **-4.63** | -8.64 | -4.10 | -2.27 | -4.91 |

Study years: ORB 2016-2023, VWAP 2018-01 -> 2023-09.

## VWAP trend: replicates, but costs take it

- **The published QQQ result reproduces on NQ with no costs.** Study years: Sharpe 2.33, +849%, drawdown -10.2%, 17.5% of
  trades win (published: 2.1, +671%, -9.4%; 17% in the QuantConnect rebuild).
- **It trades 17-18 times a day.** NQ earned $9.32 a trade before costs over all years against $14.50 for a round trip.
  Break-even cost is 0.64x the assumed cost on NQ, 0.09x on ES and 0.17x on GC. ES and GC don't cover commission alone.
- **The study years were the best years.** With no cost NQ's Sharpe was 0.75 before them and 0.49 after.
- Checking the signal every 5 / 15 / 30 minutes cuts the cost (NQ all years, 1x: -0.43 / 0.05 / 0.38), but all three lose
  after the study period (-0.34 / -0.52 / -0.43).

## ORB: weak on NQ only

- NQ is positive after costs in every period except before 2016; t = 1.8 over 16 years, the best of six strategy-market
  pairs, so not clear of luck. After the study t = 0.75. At 2x cost the 16-year edge is gone.
- It passes the page's own gate (newest 30%, 2x cost) with Sharpe 0.55, t = 1.2.
- 20% of NQ trades win, 80% are stopped. Without its best 20 days of 4,083 the net total is slightly negative. That is
  partly how a tight-stop, hold-to-close rule works, but it means long losing stretches.
- ES has no edge before costs. Gold has a small one that costs remove. GC on 09:30-16:00 hours: 0.19 at 1x, -0.23 after study.
- Trading either side of the range (the page's "strategy rule" box) is worse on NQ (0.04 vs 0.45) than trading only in the
  first bar's direction (its "how it works" steps).
- Filtering for high opening volume doesn't rescue it consistently: NQ 0.46 (above average) and 0.34 (top fifth).

## Limits

- The ORB paper's edge is in picking 20 unusual-volume stocks a day. One future can't test that; this tests the breakout rule.
- 1-minute bars can't order events inside the entry bar (5% of NQ ORB trades). Counted as stopped; the optimistic
  reading gives NQ 0.64 instead of 0.45 at 1x.
- Slippage is assumed, constant across years. Half a tick would suit liquid flips better; stops at the open could be worse.
- Half days and days with missing data are dropped (NQ 155 of 4,238; GC 303 of 3,446).
