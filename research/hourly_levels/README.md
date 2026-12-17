# Hourly level retracements

After each hour of the futures day ends, how often does price trade back to that hour's levels, how long does it
take, and how far does it go the other way first? Descriptive statistics only (% of hours, median minutes, MAE).
NQ 2010, ES 2011 and GC 2013 onwards, all to 9 Dec 2026, 1-minute data.

Explorer page: `explorer/index.html` (also a claude.ai artifact). Every cell: `results/cells.csv.gz`; reach % by
hour × level for every window: `results/report.txt`.

Run: `python3 research/hourly_levels/build.py`, `summarise.py`, `export_page.py` (from the repo root). The per-level
rows (`research/output/hourly_levels/rows_<sym>.parquet`) contain prices and are git-ignored.

## Definitions

- **Hours:** the 22 one-hour bars from 18:00 to 15:00 New York time, aligned to the 18:00 futures day.
- **Levels:** high, 75%, mid, 25%, low (measured up from the low), open, close.
- **Start:** the first price after the hour ends.
- **Windows:** next hour; to 11:00; to the RTH close (NQ / ES 16:00, GC 13:30); to 17:00. Plus **RTH only** for hours
  ending by the RTH open: from the RTH open (09:30, GC 08:20) to the RTH close, start = the RTH open. The hour's
  close is the starting price, so it only appears in RTH only.
- **Reached:** a 1-minute high at or above a level above the start, or a low at or below a level below it.
- **MAE:** furthest move from the start away from the level, up to and including the minute that reaches it, in
  widths of the hour and in points.
- **Splits:** distance level → start (hour widths), level above / below the start, start vs the hour (above, upper
  half, lower half, below), hour closed up / down, hour width vs the same hour's last 20, ATR regime, VIX, weekday.
- Roll days, the day after and partial sessions are left out.

**Check against the earlier notebook** (`research/prior_work/notebooks/hourly_range_mid__open_retracements_9`):
measured from the end of the 07:00 hour to 16:00, the 07:00 midpoint is reached 94.1% and the 07:00 open 88.5%,
the notebook's 94.19% and 88.46%. Counting only from the 09:30 open (RTH only) it is 81% and 78%.

## Findings

1. **Overnight levels almost always come back by the RTH close.** Midpoint of the 18:00, 00:00, 06:00 and 07:00
   hours: 94-97% on NQ and ES, 91-95% gold. The 08:00 hour: 92% NQ / 91% ES / 82% GC. Highs and lows a few points
   lower (07:00 high 89%, low 88%, NQ).
2. **"During RTH only" is much lower for the early hours.** Counting from the RTH open, the midpoint of the 18:00 hour
   is reached 64% (NQ), the 06:00 hour 68%, 07:00 81%, 08:00 87%. Much of the overnight revisiting happens before
   09:30.
3. **Next hour: the midpoint comes back most, the extremes least.** Median over all hours, NQ: mid 68%; 75% / 25%
   levels a little lower; high and low 30-71% (all three symbols). ES and gold the same within a few points. Time of day matters more
   than level: the 08:00 hour's midpoint 84% (NQ) the next hour, the 10:00 hour's 57%, the 15:00 hour's 46%, because
   the 16:00 hour after it is quiet (ES the same; gold 65%).
4. **Fast and shallow.** When the next hour does come back, the median time is 4-9 minutes and the median move the
   other way first is about 0.1 of the hour's width (quarter levels and mid 4-6 min, high / low 7-9 min).
5. **Splits that move it:**
   - **Hour direction:** after an up hour the next hour takes the high again 69-72% and the low 28-29%; after a down
     hour the low 64-68%, high 29-31%. Mid 65-72% either way.
   - **Start position:** starting in the upper half → high again 67-74%, low 26-29%; lower half the reverse.
   - **Width:** narrow hours (< 0.75× normal) see the next hour return to the mid 78-81%, wide ones (≥ 1.25×)
     57-59%.
   - **Distance:** levels within 0.25 hour widths of the start are reached 84-85% next hour; 0.5-1 width away
     44-52%.
6. **RTH afternoon hours: the high is reached more than the low.** NQ and ES next-hour rates for the high run 4-10
   points above the low from 09:00 to 15:00; gold shows no gap.

Small cells (under 30 hours) are grey in the explorer.
