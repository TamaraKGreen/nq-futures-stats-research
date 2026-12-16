# Value-area re-entry ("open outside, close back inside, traverse")

**Claim tested** (from a video): if the session opens outside the previous day's value area and a 5-minute candle
closes back inside, price traverses the whole value area about 90% of the time. The video didn't say whether it
meant the RTH session or the whole day, so both are tested, along with every range from 1 hour to a week.
NQ 2010, ES 2011 and GC 2013 onwards, all to 9 Dec 2026, 1-minute data.

Explorer page: `explorer/index.html` (also a claude.ai artifact). Tables: `results/`.

## Findings

1. **About 50%, not 90%.** After the trigger, the far edge is reached a median 47% of the time across ranges,
   symbols, sides and triggers. Half the cells fall between 42% and 50%; the highest is 56%, and the lowest is gold
   RTH against the prior full-day value area at 25%. Examples: NQ RTH opening above 48%; full day 48–52%; 1h 47%;
   week 45–50%.
2. **A random walk does the same.** The baseline uses the real path after the trigger with its direction removed,
   so it has the same distance, time left and volatility. It lands within ±3 percentage points of the real rate in
   almost every cell. The close back inside matters because it puts price closer to the far edge, not because it
   changes direction.
3. **90% does occur, but only by geometry.** It happens when the trigger close lands within half a value area of the
   far edge, and the random walk gets the same. Examples: ES 4h 91% vs 90%; 1h 82–88% vs 83–88%. The same goes for
   narrow value areas (62–74%, random walk 61–68%) and for wide ones (15–36%, random walk the same).
4. **Value-area width in fifths** (16 Dec), cut two ways: width ÷ ATR, where ATR is the mean high–low of the last
   14 ranges of the same type and slot, and width as % of price.
   - Both sort the odds steeply. Narrowest fifth 60–75%, widest 15–30%. Example: NQ RTH opening above, by
     width ÷ ATR, 63 / 59 / 50 / 37 / 21%.
   - The random walk moves in step. Most fifths land within ±5 percentage points of the real rate, with no pattern
     from narrow to wide. The bigger gaps (up to ±15–20) are small samples: weekly ranges, or one symbol and side
     with a few hundred ranges.
   - The narrowest fifth never reaches 90%. Width tells you the distance, not anything extra.
   - The ES / NQ "RTH open above" extra appears in most fifths, a little larger in the middle and wider ones.
   - Splits: `results/context.csv` (contexts `va_atr_q`, `wp_q`); cut points: `results/quintile_bounds.csv`.
5. **One steady extra: RTH opens ABOVE the value area on ES and NQ.**

   | Cell | Reached the far edge | Random walk | Difference (t) | Years ahead |
   |---|---|---|---|---|
   | ES, prior full-day value area | 47% | 41% | +6.3 pp (t 4.5) | 14 of 16 |
   | ES, prior RTH value area | — | — | +4.6 pp (t 3.3) | — |
   | NQ, prior full-day value area | 45% | 41% | +3.9 pp (t 3.2) | — |
   | NQ, prior RTH value area | — | — | +2.3 pp (t 1.9) | — |

   - The same opens show it even with no trigger: from the open, +3 to +4 pp (t ≈ 4–5).
   - Opens below have no matching effect, and gold shows none either way.
   - It fits the session study's "up moves hold, down moves get bought" only partly. It is a gap-up fill tendency,
     a few points in size.
   - About 400 cells were tested here, so treat t ≈ 3 cells singly with care. The ES cell is consistent across
     years and in both halves of the sample.
6. **The path is choppy.**
   - 35–90% of triggered ranges close back outside on the opening side before reaching the far edge, depending on
     the range and trigger. Single 5-minute closes on the full day are at the top (83–91%).
   - The median move against the trigger before the far edge is 0.25–0.7 of a value area.
   - Two closes or a 30-minute close in place of one 5-minute close change the far-edge rate by a few points,
     roughly as the random walk does.
7. **Prior high / low instead of the value area:** same story. Rates are lower because the distance is wider, and
   they match the random walk.

## Definitions

- **Profile:** previous range of the same type. 1-minute volume is spread evenly from each bar's low to its high.
  The POC is the busiest tick, and the value area is 70% of volume grown from the POC (as `research/stats/value_area.py`).
- **Ranges:**
  - 1h (clock hours);
  - 4h (blocks from 18:00);
  - Asia 18:00–02:00;
  - London 02:00–08:00;
  - RTH (NQ / ES 09:30–16:00, GC 08:20–13:30) against the prior RTH profile and against the prior full-day profile;
  - full day 18:00–17:00;
  - week.
- **Trigger bars, scaled to the range:**
  - 1h → 5m;
  - 4h → 15m;
  - sessions and day → 5m and 30m;
  - week → 1h and 4h.
  - Each trigger is tested as one close inside or two in a row. A "none" variant measures from the open.
- **Outcome window:** to the end of the same range.
- **Random walk:** 0.5 × [the path from the trigger moved that far up] + 0.5 × [moved that far down].
- **Exclusions:** partial sessions, ranges with under half their bars, and pairs with a contract roll between or
  inside them (roll sessions from `research/pivots/core.py`).

## Run

```bash
python3 research/value_area/build.py          # events per symbol -> research/output/value_area/ (prices, not committed)
python3 research/value_area/summarise.py      # results/*.csv, results/report.txt
python3 research/value_area/export_page.py    # explorer/index.html
```
