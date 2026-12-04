# Naked session POCs (NQ)

`naked_poc.py` - how often a session's POC gets traded again after the session ends, how fast, and what price does at
the first touch. Method in the script's docstring: sessions Asia 19-02 / London 02-08 / NY AM 08-12 / NY PM 12-17 (NY
time), 1-point profile rows from 1m bars (volume spread over each bar's range), back-adjusted prices, full sessions
only. Dev = 2020-01 to 2025-07-09 (5,484 POCs), OOT = 2025-07-10 to 2026-11-24 (1,383).
Output: `naked_poc_stats.json`, per-POC rows in `naked_poc_rows.csv.gz`.

## Fill rates (dev / OOT)

| POC from | next session | RW | next day | 5 days |
|---|---|---|---|---|
| Asia | 76 / 70% | 76 / 70% | 92 / 87% | 96 / 94% |
| London | 85 / 83% | 85 / 83% | 90 / 86% | 95 / 93% |
| NY AM | 68 / 68% | 68 / 63% | 79 / 82% | 91 / 93% |
| NY PM | 49 / 61% | 49 / 57% | 82 / 83% | 91 / 92% |

By distance of the POC from the next session's open (% of price):

| distance | share | next session | RW | next day | 5 days |
|---|---|---|---|---|---|
| < 0.1% | 45% | 92 / 93% | 91 / 92% | 97 / 96% | 99 / 98% |
| 0.1-0.25% | 28% | 67 / 76% | 67 / 71% | 85 / 89% | 93 / 95% |
| 0.25-0.5% | 16% | 46 / 45% | 46 / 44% | 74 / 73% | 89 / 90% |
| 0.5-1% | 8% | 25 / 27% | 25 / 24% | 59 / 57% | 81 / 80% |
| > 1% | 3% | 11 / 14% | 12 / 8% | 47 / 48% | 72 / 78% |

Still naked at the start of trading day k -> hit during day k (dev): day 1 84%, day 2 24%, day 3 20%, day 4-5 ~12%,
day 6-9 ~5-10%, day 10 4%. OOT the same shape (83, 30, 22, 13, 8...).

## What it means

- **No magnet.** Next-session fill rates equal the random-walk benchmark at the same distance, in every session and
  distance bucket (dev differences < 1 point). POCs get revisited because they sit close to price, not because they
  pull it. OOT runs a few points above RW (70.5 vs 68.3% overall), not enough to call an effect.
- **No bounce edge.** First touch: price moved 0.1% back to the side it came from before 0.1% through 55.8% of the
  time (dev and OOT); the session midpoint, a level with no volume meaning, does 56.2 / 57.3% (p 0.64 / 0.45). At 0.2%
  both are ~52%.
- **Usable as a map, not a signal:** distance tells you how likely a revisit is. A POC more than ~0.5% away has about
  a 1 in 4 chance next session and ~60% by the end of the next day; one that survives a full day gets much less likely.

Used by `Session Volume Profile.txt` in the Pine repo (research rows in its table).
