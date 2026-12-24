# Time Based Ranges (TBR) windows vs a random walk

`tbr_windows.py` tests the setup from TBR Academy's free-course page on NQ 1-minute data, 2010-06 to 2026-11. The
page outlines it like this (New York time):

1. **Mark** the high and low of a one-hour window: London 01:12-02:12, New York 08:12-09:12.
2. **Wait** for price to take one side of the range.
3. **Plan** for price to trade to the opposite end.

The full course rules (entry trigger, stop, filters) are not on the public page. This tests the outline as stated.

**Benchmark.** From the moment of the break, the opposite end is one range-width away. One range-width *beyond* the
broken side is the same distance in the other direction. Under a random walk the two are equally likely over the same
time left. So the test is **traverse** (reaches the opposite end) against **continuation** (reaches one range beyond),
and **which comes first**.

**Periods.**
- Dev: 2010-2022.
- Holdout: 2023 to Jul 2025.
- Out of time (OOT): Jul 2025 to Nov 2026, looked at once.

CIs are 95% block bootstraps over days. London has fewer early-year days because many 01:xx minutes have no trades
before 2016 (days with under 50 bars in the window are dropped).

## Results (all days)

| window, horizon | period | days | break % | traverse % | continuation % | edge pts (95% CI) | traverse first % |
|---|---|---|---|---|---|---|---|
| London, to 05:00 | dev | 2376 | 99.2 | 46.6 | 49.4 | -2.8 (-6.0, 0.3) | 47.1 |
| | hold | 651 | 99.2 | 44.1 | 53.7 | -9.6 (-15.2, -2.6) | 44.3 |
| | OOT | 356 | 99.2 | 44.2 | 43.3 | 0.8 (-9.6, 10.5) | 49.8 |
| London, to 08:12 | dev | 2377 | 99.8 | 60.6 | 61.3 | -0.6 (-3.7, 2.2) | 48.4 |
| | hold | 651 | 99.7 | 59.9 | 67.2 | -7.2 (-13.3, -0.8) | 45.2 |
| | OOT | 356 | 100 | 58.1 | 56.2 | 2.0 (-8.4, 11.0) | 49.5 |
| New York, to 12:00 | dev | 3203 | 99.5 | 61.1 | 60.7 | 0.4 (-1.9, 3.3) | 50.0 |
| | hold | 649 | 99.2 | 55.3 | 55.7 | -0.5 (-7.1, 6.2) | 50.2 |
| | OOT | 355 | 99.7 | 60.7 | 55.3 | 5.4 (-3.4, 13.1) | 55.4 |
| New York, to 16:00 | dev | 3120 | 99.8 | 69.4 | 69.6 | -0.2 (-2.3, 2.6) | 49.9 |
| | hold | 624 | 99.5 | 63.4 | 65.2 | -1.8 (-7.6, 4.5) | 50.5 |
| | OOT | 346 | 99.7 | 64.9 | 61.7 | 3.2 (-5.3, 10.5) | 54.4 |

Split by range size (small / normal / big thirds against the window's own prior 20 days) in `tbr_stats.json` and the
script output. Small ranges get traversed more (about 70% vs 50% for big by 12:00 on NY) - but they get *continued*
just as much, so it is the size, not an edge.

## What it means

- **Step 2 is close to automatic.** Price takes one side of the range on about 99% of days. Price also comes back
  inside after breaking out on about 97% of days.
- **Step 3 is a coin flip.** After the break, price reaches the opposite end about as often as it reaches one range
  beyond the broken side. Dev edge is -2.8 to +0.4 points, with every CI spanning zero. When either is hit, the
  opposite end comes first 47-50% of the time.
- **The holdout goes against it.** London in the holdout leans the *other* way (continuation more likely, CIs below
  zero).
- **OOT is not significant.** NY OOT leans slightly toward traverse (+3 to +5 points, CI spanning zero). Only one
  size cell of 24 clears zero in OOT (NY normal-size, +9 points), with nothing behind it in dev. That is about what
  chance gives across that many cells.
- **As a trade.** Fading the break at the range edge, aiming for the opposite end with a stop the same distance
  beyond, wins about half the time before costs. Slippage and commissions then make it a loser.
- **Stops have to be wide.** On the days that do traverse, price first runs a median 0.4-0.6 range-widths past the
  broken edge, and 1.1-2.1 range-widths at the 90th percentile.
- **Why it looks good on charts.** The range almost always breaks, and the opposite end is reached 45-70% of the time
  depending on window and time allowed. Those are real rates, but they come from the range's distance and the time
  available, not from the time window.

Whatever extra rules the paid course adds (confirmation, entry model, filters) would need their own test. The window
itself, as outlined, carries no edge over a random walk on NQ.

## Placebo windows: is the timing special?

`tbr_placebo.py` runs the same test for every one-hour window starting in 5-minute steps around each session, plus
every minute near :12:
- London band: 00:00-03:30, 67 windows.
- New York band: 06:00-10:30, 79 windows.

Each window gets the same time after it ends (+168 min, which matches 05:00 / 12:00 for the real windows, and
+408 min). All windows in a band are scored on the same days. The test is where the real window ranks among its band
(percentile). Any bias in the mirror benchmark applies to every window equally, so it cancels in this comparison.

| window, time after end | period | traverse % (band median) | percentile | edge pts (band median) | percentile |
|---|---|---|---|---|---|
| London 01:12, +168 | dev | 44.4 (42.8) | 58 | -3.9 (-4.7) | 72 |
| | hold | 44.0 (43.9) | 54 | -9.8 (-6.6) | 6 |
| | OOT | 44.2 (40.8) | 90 | +0.8 (-2.3) | 91 |
| London 01:12, +408 | dev | 62.8 (63.3) | 42 | -1.4 (-1.4) | 52 |
| | hold | 65.6 (67.1) | 31 | -7.4 (-4.6) | 12 |
| | OOT | 61.7 (60.8) | 57 | -0.3 (-2.5) | 79 |
| New York 08:12, +168 | dev | 61.4 (61.1) | 68 | +0.4 (-1.9) | 90 |
| | hold | 55.2 (55.9) | 37 | -0.6 (+0.3) | 46 |
| | OOT | 60.8 (60.1) | 67 | +4.7 (+1.9) | 98 |
| New York 08:12, +408 | dev | 69.4 (69.3) | 54 | -0.3 (-1.4) | 84 |
| | hold | 63.4 (64.4) | 22 | -1.8 (-1.3) | 43 |
| | OOT | 64.8 (65.1) | 38 | +2.9 (+0.3) | 97 |

Results:
- **The traverse rate is not about the timing.** The real windows sit in the middle of their bands (22nd-68th
  percentile, one 90th). Ranges starting at other times reach the opposite end just as often. The band's spread is
  mostly range size: windows that take in the 09:30 open are much wider and traverse far less (as low as 8-12%).
- **London 01:12 is not special.** Its edge ranks 72nd, 6th and 91st percentile across the three periods, with no
  consistent direction.
- **New York 08:12 is a bit "less bad" than its neighbours, in two of three periods.** Its edge ranks 84th-98th
  percentile in dev and OOT, but 43rd-46th in the holdout. Its absolute edge stays near zero (-0.3 to +4.7 points),
  and most nearby windows lean slightly toward continuation instead. In dev the best-ranked starts are 07:35-07:55,
  not 08:12. The OOT top five cluster at 08:12-08:18, but minute-apart windows share almost the same range, so that
  cluster is one result counted five times, and the holdout doesn't back it.

Conclusion: the 01:12 and 08:12 starts don't produce reversals through the range any more than other one-hour ranges
do. The NY window's slight relative edge in 2 of 3 periods is worth watching, but it is near zero in absolute terms
and failed the holdout.

## Start minutes ending in 1, 3 or 7 (07:00-10:00)

`tbr_minutes.py` runs every one-hour window starting each minute from 07:00 to 10:00 (181 windows) and compares:
- **ends in 1/3/7:** 07:01, 07:03, 07:07, 07:11, ... 09:57 (54 windows);
- **strict :01/:03/:07:** 07:01 07:03 07:07 08:01 08:03 08:07 09:01 09:03 09:07 (9 windows);
- against every other start minute.

The comparison is paired by day (group average minus other-minutes average on the same day), with a 95% block
bootstrap over days.

| group, time after window | period | traverse diff pts (CI) | edge diff pts (CI) |
|---|---|---|---|
| ends 1/3/7, +168 | dev | +0.53 (0.48, 0.58) | +0.06 (-0.02, 0.15) |
| | hold | +0.47 (0.36, 0.56) | +0.11 (-0.09, 0.28) |
| | OOT | +0.49 (0.33, 0.62) | -0.03 (-0.28, 0.25) |
| strict :01/:03/:07, +168 | dev | +6.44 (6.01, 6.87) | -0.33 (-1.05, 0.34) |
| | hold | +6.40 (5.34, 7.29) | -0.60 (-2.42, 0.77) |
| | OOT | +6.21 (4.82, 7.56) | -0.18 (-2.86, 2.24) |
| ends 1/3/7, +408 | dev / hold / OOT | +0.23 / +0.25 / +0.25 | +0.03 / +0.10 / +0.15 (all CIs span 0) |
| strict :01/:03/:07, +408 | dev / hold / OOT | -2.73 / -2.19 / -2.94 | +0.10 / -0.56 / +0.37 (all CIs span 0) |

The traverse differences are *where in the hour* the windows sit, not the minute itself. The strict starts are all in
the first 7 minutes of each hour, so none of their windows straddle the 09:30 open the way 08:31-09:29 starts do. Those
straddling windows are wide and rarely traversed, which pulls the "other" average down. Against their own neighbours
(non-1/3/7 starts within 5 minutes), the strict starts differ by -0.1 to +0.1 traverse points and -0.0 to +0.5 edge
points. The edge (traverse vs continuation) never differs from the other minutes in any period. A start minute ending
in 1, 3 or 7 behaves like any other minute.
