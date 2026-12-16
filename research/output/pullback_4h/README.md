# Pullbacks into the prior 4h candle, by 20% zone

Script: `research/ranges/pullback_4h.py`. Data: NQ, ES and GC 1-minute, 2010 → 2026 (same 15-year set and valid-
session rule as `range_descriptive` / `break_context`). Output: `summary.csv` (every split, real and baseline);
`candles.parquet` (one row per candle, gitignored).

## Definitions

- **Candle:** each 4h block of the CME day from 18:00 (18-22, 22-02, 02-06, 06-10, 10-14 and the 3-hour 14-17
  block). Bull = close − open above 10% of the candle's range, bear = below −10%. Dojis (about 20%) are left out.
  NQ: 10,439 bull and 8,944 bear candles.
- **Zones** run from the candle's extreme in its own direction. For a bull candle, zone 1 is the top 20% (high down
  to 80% of the range) and zone 5 the bottom 20%. "Through" means past the low. Bear candles are mirrored from the
  low.
- **Pullback rate for zone k:** share of candles where price trades into zone k after the candle closes, within the
  next 4h (240 CME trading minutes, across the session break). Price starts at the close, so zones at or above the
  close count as reached (100%).
- **Before the new extreme:** share that reach the zone before price takes out the candle's high (bull) / low
  (bear), within one trading day. **Stop zone:** among candles whose extreme was taken out, the zone where the
  deepest pullback before it ended.
- **Baseline (in brackets):** each candle is paired with another candle from the same 4h block and year. That
  candle's real forward path is re-anchored on this close, rescaled to this block's normal range size, and
  measured against this candle's zones. It keeps geometry (close position, candle size, time of day) and drops any
  link between this candle and what follows.

## Bull candles: next 4h (baseline in brackets)

| close in | n (NQ) | zone 2 (≥20%) | zone 3 (≥40%) | zone 4 (≥60%) | zone 5 (≥80%) | through low | new high |
|---|---|---|---|---|---|---|---|
| **NQ** zone 1 | 5,518 | 80.2 (80.8) | 52.8 (55.5) | 35.9 (39.3) | 25.0 (29.3) | 18.2 (22.1) | 82.3 (84.0) |
| NQ zone 2 | 3,084 | – | 82.9 (82.1) | 58.9 (58.9) | 41.8 (44.4) | 30.1 (33.1) | 61.6 (63.4) |
| NQ zone 3 | 1,361 | – | – | 83.8 (82.7) | 61.5 (62.8) | 48.6 (48.3) | 47.5 (49.4) |
| **ES** zone 1 | 5,381 | 83.5 (82.6) | 56.7 (57.4) | 39.2 (41.8) | 27.5 (31.1) | 20.0 (23.8) | 81.8 (83.9) |
| ES zone 2 | 3,110 | – | 84.2 (82.7) | 60.8 (60.1) | 43.7 (43.8) | 32.4 (33.8) | 61.5 (64.1) |
| **GC** zone 1 | 3,320 | 85.8 (84.4) | 59.2 (58.5) | 41.3 (40.5) | 28.6 (29.6) | 19.7 (21.2) | 80.8 (82.8) |
| GC zone 2 | 2,624 | – | 83.4 (83.2) | 59.2 (60.0) | 42.3 (42.1) | 29.3 (30.5) | 62.1 (62.6) |

Few candles close in zones 4-5 (NQ 449 and 27). They are in `summary.csv`.

## Bull candles closing in zone 1: what happens before the new high

Within one trading day, 94% of NQ / ES and 93% of GC bull candles that closed in the top 20% go on to take out the
high. Median time to the new high is 13 minutes on NQ (baseline 9), 14 on GC (12).

| reaches before the new high | NQ | ES | GC |
|---|---|---|---|
| zone 2 | 49.6 (46.7) | 54.9 (47.6) | 54.1 (51.8) |
| zone 3 | 26.1 (25.0) | 29.4 (25.3) | 30.1 (27.5) |
| zone 4 | 17.2 (16.9) | 19.4 (17.4) | 20.5 (18.0) |
| zone 5 | 13.1 (12.8) | 14.7 (13.1) | 15.8 (13.3) |
| through the low first | 10.7 (9.8) | 11.7 (10.2) | 12.8 (10.6) |

Where the pullback stops before the new high (NQ, closed in zone 1, candles that made the new high):

| stops in | zone 1 | zone 2 | zone 3 | zone 4 | zone 5 | through the low |
|---|---|---|---|---|---|---|
| NQ | 53.7% (56.3) | 24.6 (22.8) | 9.3 (8.4) | 4.2 (4.2) | 2.4 (2.6) | 5.8 (5.7) |
| GC | 49.5 (51.4) | 25.6 (25.9) | 10.1 (9.9) | 5.0 (4.5) | 2.8 (2.6) | 7.0 (5.7) |

## Bear candles: next 4h

| close in | zone 2 | zone 3 | zone 4 | zone 5 | through high | new low |
|---|---|---|---|---|---|---|
| NQ zone 1 (n 3,591) | 86.9 (82.0) | 60.7 (56.2) | 41.4 (38.2) | 27.8 (26.4) | 18.9 (19.6) | 81.9 (80.0) |
| NQ zone 2 (n 2,982) | – | 85.7 (82.7) | 61.4 (58.4) | 41.9 (41.2) | 29.6 (30.0) | 58.3 (58.2) |

ES and GC are similar (ES zone-1 closes: zone 3 reached 63% vs 57% baseline, GC 61% vs 58%).

## What stands out

1. **Where the candle closed decides nearly everything, and that is geometry.** A bull candle closing in the top
   20% trades back into zone 3 (40% retracement) about 53-59% of the time within 4h, and through its low about
   18-20%. One closing in zone 2 trades into zone 4 about 59-61% of the time. The baseline gives almost the same
   numbers.
2. **NQ / ES bull candles: pullbacks stop a little short of geometry in the deep zones.** For zone-1 closes,
   zones 4, 5 and "through" are reached 3-4 points less often than the baseline (NQ through the low 18.2% vs
   22.1%). This holds in both 2010-21 and 2022-26. It is the same pattern as in the range-break study: deep
   retracements fall short of what the path's volatility implies. Gold matches the baseline.
3. **Bear candles bounce more than geometry.** NQ bear candles closing in their bottom 20% trade back into zone 2
   / 3 within 4h 87% / 61% of the time, against 82% / 56% for the baseline. ES (63% vs 57% to zone 3) and GC (61%
   vs 58%) agree, in both periods. This is consistent with the long-run upward drift: down candles get retraced
   more, up candles a little less.
4. **ES and GC pull back more before the new high than the baseline.** For zone-1 bull closes, ES reaches zone 2
   before the new high 55% vs 48% (2010-21: 57% vs 48%; 2022-26: 50% vs 47%), and GC 54% vs 52%. NQ is closer to the
   baseline (50% vs 47%). The new high still comes on about 94% of candles.
5. **Time of day and size mostly set the depth.** The 22-02 and 02-06 candles are small, and the next block is
   busier, so NQ bull candles from those blocks (all close zones) trade through their low within 4h 44-46% of the time. For 10-14
   and 14-17 candles it is 12-17%. Real depth from the 10-14, 14-17 and 18-22 candles falls 3-6 points short of
   the baseline in zones 5 / through.
   Large candles (> 1.33× normal) both retrace deeper than the baseline (zone 4: 36% vs 32%, through 16% vs 12.5%)
   and make the new high more often (70% vs 63%). Small candles (< 0.75×) move less than the baseline in both
   directions. The baseline rescales every path to normal size, so it misses volatility persisting from one 4h
   block to the next.

## Caveats

- Descriptive, overlapping events: one candle's forward window overlaps the next candle.
- "Within 4h" is CME trading minutes and runs across the 17:00-18:00 break and weekends.
- The bull / bear threshold (body > 10% of the range) leaves out about 20% of candles as dojis.
