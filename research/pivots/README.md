# Floor and Camarilla pivots: daily and weekly, NQ / ES / GC

```bash
python3 research/scripts/build_15y.py        # 1-minute NQ / ES / GC to 2026-12-09 (~30 s, once)
python3 research/pivots/validate_prior.py    # checks of the earlier pivot work (~1 min)
python3 research/pivots/descriptive.py      # descriptive tables -> results/desc_*.csv, desc_summary.txt
python3 research/pivots/conditional.py      # RTH touch rates by condition -> results/cond_*.csv, cond_summary.txt
python3 research/pivots/events.py            # one row per period x level (~1 min, not committed)
python3 research/pivots/analysis.py          # tables -> results/*.csv and results/summary.txt
```

Data: 1-minute NQ 2010-06 / ES 2011-12 / GC 2013-08 to 2026-12-09 (topped up from NinjaTrader in Dec 2026, see
`DATA.md`). Day = futures day 18:00-17:00 ET; week = Sunday 18:00 - Friday 17:00. Levels come from the prior
day / week, as TradingView draws them. Periods that straddle a contract roll are dropped (levels from the old
contract, prices from the new), as are holiday sessions (< 1,000 bars). Fit period (dev) = to 2022, check period
(oot) = 2023-01 to 2026-12. Code: `core.py` (periods, rolls, formulas), `descriptive.py`, `conditional.py`, `events.py`, `analysis.py`.

## 1. Descriptive statistics

Plain frequencies: how often each level trades, where the period closes relative to the levels, when the first
touch happens, and RTH touch rates by condition (1.7). Whole futures day (18:00-17:00 ET) or week, not just RTH. Definitions:

- **touched**: the period's high reaches a level above the open, or its low reaches a level below the open.
- **closed beyond**: the period's close (17:00 ET; Friday 17:00 for weeks) is on the far side of the level from the open.
- **closed beyond when touched**: the same, counting only periods in which the level was touched.
- **furthest level reached**: the highest level at or below the period's high, and the lowest at or above its low
  (so "high's furthest = PP" means the high got to PP but not R1).
- Floor R4 / R5 here are R3 + range and R4 + range, as in the Daily Floor Pivots indicator. Camarilla C = prior close.

All three markets look alike; the 2023+ column shows that recent years match the long run. Full tables, including
2023+ for every market and the opening-zone tables for ES and GC: `results/desc_*.csv` and `results/desc_summary.txt`.

### 1.1 Daily floor pivots

**day floor: touched / closed beyond / closed beyond when touched (%, all years; number of periods in brackets)**

| level | NQ (4,002) | ES (3,703) | GC (3,063) | NQ 2023+ touched |
|---|---|---|---|---|
| R5 | 0.1 / 0.0 / 50 | 0.1 / 0.0 / 0.0 | 0.3 / 0.1 / 40 | 0.2 |
| R4 | 0.4 / 0.3 / 71 | 0.5 / 0.2 / 50 | 1.2 / 0.7 / 55 | 0.5 |
| R3 | 5.0 / 2.7 / 55 | 4.7 / 2.6 / 56 | 7.7 / 3.9 / 51 | 4.6 |
| R2 | 17 / 10 / 59 | 16 / 9.1 / 56 | 18 / 10 / 53 | 18 |
| R1 | 47 / 26 / 56 | 46 / 26 / 56 | 42 / 21 / 50 | 47 |
| PP | 74 / 38 / 51 | 75 / 38 / 50 | 77 / 39 / 50 | 74 |
| S1 | 41 / 19 / 47 | 41 / 19 / 47 | 41 / 20 / 49 | 42 |
| S2 | 18 / 8.6 / 48 | 18 / 8.4 / 46 | 17 / 8.5 / 49 | 19 |
| S3 | 8.1 / 3.4 / 42 | 8.1 / 3.4 / 42 | 7.5 / 4.0 / 53 | 8.7 |
| S4 | 1.5 / 0.7 / 47 | 1.8 / 0.7 / 39 | 1.7 / 0.9 / 49 | 1.8 |
| S5 | 0.4 / 0.1 / 38 | 0.5 / 0.2 / 47 | 0.4 / 0.2 / 58 | 0.8 |


**day floor: where it closes, and the furthest level reached (% of periods)**

| close zone | NQ | ES | GC |
|---|---|---|---|
| >R5 | 0.0 | 0.0 | 0.1 |
| R4-R5 | 0.3 | 0.2 | 0.6 |
| R3-R4 | 2.4 | 2.4 | 3.2 |
| R2-R3 | 7.6 | 6.6 | 5.8 |
| R1-R2 | 16 | 17 | 12 |
| PP-R1 | 33 | 33 | 30 |
| S1-PP | 22 | 22 | 28 |
| S2-S1 | 10 | 11 | 12 |
| S3-S2 | 5.2 | 5.1 | 4.5 |
| S4-S3 | 2.8 | 2.7 | 3.2 |
| S5-S4 | 0.5 | 0.5 | 0.6 |
| <S5 | 0.1 | 0.2 | 0.2 |

| level | high's furthest: NQ | ES | GC | low's furthest: NQ | ES | GC |
|---|---|---|---|---|---|---|
| R5 | 0.1 | 0.1 | 0.3 | 0.0 | 0.0 | 0.0 |
| R4 | 0.4 | 0.4 | 0.9 | 0.0 | 0.0 | 0.0 |
| R3 | 4.5 | 4.2 | 6.5 | 0.0 | 0.1 | 0.0 |
| R2 | 12 | 12 | 10 | 0.1 | 0.1 | 0.1 |
| R1 | 30 | 30 | 24 | 17 | 16 | 13 |
| PP | 45 | 46 | 48 | 41 | 42 | 46 |
| S1 | 8.3 | 7.9 | 10 | 23 | 23 | 24 |
| S2 | 0.1 | 0.1 | 0.1 | 10 | 10 | 10 |
| S3 | 0.0 | 0.0 | 0.0 | 6.6 | 6.3 | 5.8 |
| S4 | 0.0 | 0.0 | 0.0 | 1.1 | 1.3 | 1.3 |
| S5 | 0.0 | 0.0 | 0.0 | 0.4 | 0.5 | 0.4 |


**day floor, NQ: where it opens, and % touched from there**

| open zone | % of periods | R3 | R2 | R1 | PP | S1 | S2 | S3 | S4 | closed up |
|---|---|---|---|---|---|---|---|---|---|---|
| S1-PP | 41 | 3.9 | 11 | 39 | 80 | 52 | 25 | 9.1 | 1.5 | 57 |
| PP-R1 | 58 | 5.5 | 21 | 52 | 71 | 34 | 13 | 7.0 | 1.4 | 54 |


The day opens between S1 and R1 on 99% of days, so the opening-zone table has only two rows. The tilt to the upside
(R1 47% vs S1 41%, 33% of closes in PP-R1 vs 22% in S1-PP) is the indices' upward drift; gold is more even.

### 1.2 Daily Camarilla

**day camarilla: touched / closed beyond / closed beyond when touched (%, all years; number of periods in brackets)**

| level | NQ (4,002) | ES (3,703) | GC (3,063) | NQ 2023+ touched |
|---|---|---|---|---|
| H5 | 15 / 8.9 / 60 | 14 / 7.9 / 57 | 16 / 8.9 / 55 | 15 |
| H4 | 39 / 22 / 57 | 39 / 22 / 57 | 38 / 19 / 51 | 39 |
| H3 | 68 / 37 / 54 | 67 / 36 / 54 | 65 / 32 / 50 | 67 |
| H2 | 78 / 42 / 54 | 77 / 41 / 54 | 77 / 38 / 50 | 77 |
| H1 | 88 / 47 / 54 | 88 / 48 / 54 | 89 / 44 / 50 | 87 |
| C | 95 / 46 / 48 | 95 / 46 / 49 | 97 / 48 / 50 | 93 |
| L1 | 85 / 39 / 45 | 86 / 38 / 45 | 87 / 42 / 48 | 84 |
| L2 | 73 / 33 / 45 | 75 / 34 / 45 | 74 / 36 / 48 | 72 |
| L3 | 63 / 29 / 45 | 64 / 29 / 45 | 63 / 30 / 48 | 62 |
| L4 | 38 / 18 / 47 | 39 / 18 / 47 | 38 / 19 / 50 | 38 |
| L5 | 18 / 8.8 / 49 | 19 / 8.6 / 46 | 17 / 8.1 / 48 | 19 |


**day camarilla: where it closes, and the furthest level reached (% of periods)**

| close zone | NQ | ES | GC |
|---|---|---|---|
| >H5 | 9.0 | 8.0 | 8.9 |
| H4-H5 | 13 | 15 | 10 |
| H3-H4 | 15 | 14 | 13 |
| H2-H3 | 5.8 | 5.6 | 6.1 |
| H1-H2 | 6.2 | 6.7 | 6.3 |
| C-H1 | 6.1 | 5.8 | 5.9 |
| L1-C | 6.0 | 6.5 | 6.8 |
| L2-L1 | 5.9 | 5.7 | 6.5 |
| L3-L2 | 4.4 | 4.5 | 5.9 |
| L4-L3 | 10 | 10 | 11 |
| L5-L4 | 9.3 | 10 | 11 |
| <L5 | 8.8 | 8.6 | 8.1 |

| level | high's furthest: NQ | ES | GC | low's furthest: NQ | ES | GC |
|---|---|---|---|---|---|---|
| H5 | 15 | 14 | 16 | 0.1 | 0.1 | 0.1 |
| H4 | 24 | 25 | 22 | 0.2 | 0.3 | 0.2 |
| H3 | 29 | 28 | 27 | 0.1 | 0.2 | 0.2 |
| H2 | 11 | 11 | 12 | 0.4 | 0.3 | 0.3 |
| H1 | 10 | 11 | 13 | 2.0 | 2.0 | 1.2 |
| C | 8.6 | 8.8 | 8.8 | 11 | 10 | 10 |
| L1 | 1.7 | 1.6 | 1.0 | 12 | 11 | 13 |
| L2 | 0.2 | 0.4 | 0.2 | 10 | 11 | 12 |
| L3 | 0.2 | 0.1 | 0.0 | 25 | 25 | 25 |
| L4 | 0.2 | 0.3 | 0.1 | 20 | 20 | 21 |
| L5 | 0.1 | 0.1 | 0.1 | 18 | 19 | 17 |


**day camarilla, NQ: where it opens, and % touched from there**

| open zone | % of periods | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 | closed up |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L2-L1 | 3.2 | 12 | 35 | 61 | 69 | 75 | 82 | 95 | 91 | 81 | 53 | 26 | 51 |
| L1-C | 50 | 13 | 35 | 65 | 76 | 88 | 98 | 90 | 77 | 66 | 40 | 19 | 54 |
| C-H1 | 40 | 16 | 41 | 71 | 82 | 92 | 96 | 82 | 70 | 59 | 34 | 16 | 57 |
| H1-H2 | 2.5 | 22 | 69 | 89 | 97 | 90 | 72 | 61 | 52 | 40 | 26 | 12 | 67 |


Camarilla levels sit much closer to the prior close than floor levels (H3 / L3 = C +/- 0.275 x prior range), so most
days trade through several of them: the close is beyond H3 or L3 on about 65% of days, and inside L1-H1 on 12%.

### 1.3 Weekly floor pivots

**week floor: touched / closed beyond / closed beyond when touched (%, all years; number of periods in brackets)**

| level | NQ (727) | ES (662) | GC (564) | NQ 2023+ touched |
|---|---|---|---|---|
| R5 | 0.0 / 0.0 / - | 0.0 / 0.0 / - | 0.0 / 0.0 / - | 0.0 |
| R4 | 0.0 / 0.0 / - | 0.0 / 0.0 / - | 0.9 / 0.7 / 80 | 0.0 |
| R3 | 3.6 / 2.1 / 58 | 3.0 / 1.5 / 50 | 7.1 / 3.4 / 48 | 3.4 |
| R2 | 17 / 11 / 67 | 16 / 10 / 60 | 20 / 10 / 49 | 13 |
| R1 | 53 / 30 / 58 | 52 / 31 / 61 | 44 / 24 / 54 | 50 |
| PP | 73 / 36 / 50 | 72 / 35 / 48 | 72 / 35 / 48 | 79 |
| S1 | 41 / 18 / 44 | 42 / 17 / 40 | 42 / 21 / 50 | 39 |
| S2 | 18 / 7.1 / 40 | 17 / 8.3 / 48 | 17 / 7.3 / 43 | 20 |
| S3 | 6.7 / 2.8 / 41 | 7.4 / 3.6 / 49 | 3.9 / 2.1 / 55 | 8.0 |
| S4 | 0.5 / 0.3 / 50 | 0.9 / 0.4 / 50 | 0.7 / 0.4 / 50 | 0.6 |
| S5 | 0.1 / 0.0 / 0.0 | 0.1 / 0.1 / 100 | 0.2 / 0.0 / 0.0 | 0.0 |


**week floor: where it closes, and the furthest level reached (% of periods)**

| close zone | NQ | ES | GC |
|---|---|---|---|
| R4-R5 | 0.0 | 0.0 | 0.7 |
| R3-R4 | 2.1 | 1.5 | 2.7 |
| R2-R3 | 8.9 | 8.2 | 6.4 |
| R1-R2 | 20 | 22 | 14 |
| PP-R1 | 32 | 34 | 28 |
| S1-PP | 19 | 17 | 28 |
| S2-S1 | 11 | 9.1 | 13 |
| S3-S2 | 4.4 | 4.5 | 5.1 |
| S4-S3 | 2.5 | 3.2 | 1.8 |
| S5-S4 | 0.3 | 0.3 | 0.4 |
| <S5 | 0.0 | 0.1 | 0.0 |

| level | high's furthest: NQ | ES | GC | low's furthest: NQ | ES | GC |
|---|---|---|---|---|---|---|
| R4 | 0.0 | 0.0 | 0.9 | 0.0 | 0.0 | 0.0 |
| R3 | 3.6 | 3.0 | 6.2 | 0.0 | 0.0 | 0.0 |
| R2 | 13 | 13 | 13 | 0.1 | 0.1 | 0.0 |
| R1 | 36 | 36 | 24 | 21 | 22 | 15 |
| PP | 41 | 42 | 43 | 38 | 36 | 43 |
| S1 | 6.0 | 6.0 | 13 | 23 | 25 | 25 |
| S2 | 0.0 | 0.0 | 0.0 | 11 | 10 | 13 |
| S3 | 0.0 | 0.0 | 0.0 | 6.2 | 6.5 | 3.2 |
| S4 | 0.0 | 0.0 | 0.0 | 0.4 | 0.8 | 0.5 |
| S5 | 0.0 | 0.0 | 0.0 | 0.1 | 0.1 | 0.2 |


**week floor, NQ: where it opens, and % touched from there**

| open zone | % of periods | R3 | R2 | R1 | PP | S1 | S2 | S3 | S4 | closed up |
|---|---|---|---|---|---|---|---|---|---|---|
| S1-PP | 36 | 3.4 | 7.5 | 47 | 84 | 55 | 29 | 7.9 | 1.1 | 57 |
| PP-R1 | 63 | 3.5 | 22 | 56 | 66 | 33 | 12 | 6.1 | 0.2 | 59 |


### 1.4 Weekly Camarilla

**week camarilla: touched / closed beyond / closed beyond when touched (%, all years; number of periods in brackets)**

| level | NQ (727) | ES (662) | GC (564) | NQ 2023+ touched |
|---|---|---|---|---|
| H5 | 13 / 8.9 / 71 | 11 / 7.0 / 61 | 17 / 8.9 / 53 | 11 |
| H4 | 42 / 25 / 60 | 42 / 25 / 60 | 39 / 21 / 55 | 41 |
| H3 | 71 / 40 / 56 | 70 / 42 / 59 | 63 / 33 / 53 | 73 |
| H2 | 82 / 45 / 55 | 81 / 48 / 59 | 73 / 40 / 55 | 83 |
| H1 | 90 / 50 / 55 | 90 / 52 / 58 | 86 / 48 / 55 | 93 |
| C | 92 / 46 / 50 | 92 / 49 / 53 | 94 / 48 / 50 | 92 |
| L1 | 84 / 39 / 46 | 84 / 39 / 46 | 86 / 42 / 49 | 83 |
| L2 | 74 / 31 / 42 | 75 / 32 / 43 | 77 / 35 / 46 | 74 |
| L3 | 64 / 28 / 44 | 63 / 26 / 41 | 66 / 30 / 45 | 65 |
| L4 | 39 / 18 / 46 | 41 / 17 / 41 | 38 / 20 / 53 | 41 |
| L5 | 16 / 7.7 / 49 | 18 / 8.3 / 46 | 16 / 6.7 / 41 | 16 |


**week camarilla: where it closes, and the furthest level reached (% of periods)**

| close zone | NQ | ES | GC |
|---|---|---|---|
| >H5 | 8.9 | 6.8 | 8.9 |
| H4-H5 | 17 | 19 | 12 |
| H3-H4 | 16 | 18 | 12 |
| H2-H3 | 5.0 | 6.2 | 6.7 |
| H1-H2 | 5.6 | 5.7 | 6.6 |
| C-H1 | 5.6 | 4.7 | 5.5 |
| L1-C | 5.5 | 5.1 | 5.3 |
| L2-L1 | 5.6 | 4.1 | 6.4 |
| L3-L2 | 3.3 | 5.6 | 5.9 |
| L4-L3 | 10 | 8.8 | 10 |
| L5-L4 | 10 | 8.6 | 13 |
| <L5 | 7.7 | 8.3 | 6.7 |

| level | high's furthest: NQ | ES | GC | low's furthest: NQ | ES | GC |
|---|---|---|---|---|---|---|
| H5 | 13 | 11 | 17 | 0.1 | 0.1 | 0.0 |
| H4 | 30 | 31 | 22 | 0.3 | 0.3 | 0.0 |
| H3 | 29 | 28 | 25 | 0.4 | 0.1 | 0.2 |
| H2 | 11 | 11 | 10 | 0.8 | 1.2 | 0.4 |
| H1 | 8.9 | 11 | 13 | 3.2 | 3.6 | 2.8 |
| C | 5.5 | 5.7 | 11 | 11 | 10 | 10 |
| L1 | 2.2 | 1.5 | 1.4 | 10 | 8.9 | 10 |
| L2 | 0.1 | 0.1 | 0.2 | 11 | 12 | 10 |
| L3 | 0.1 | 0.1 | 0.4 | 24 | 22 | 29 |
| L4 | 0.3 | 0.3 | 0.2 | 24 | 23 | 22 |
| L5 | 0.0 | 0.0 | 0.0 | 16 | 18 | 16 |


**week camarilla, NQ: where it opens, and % touched from there**

| open zone | % of periods | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 | closed up |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| L2-L1 | 5.5 | 25 | 45 | 60 | 65 | 75 | 88 | 98 | 88 | 78 | 48 | 18 | 70 |
| L1-C | 41 | 8.4 | 37 | 67 | 79 | 89 | 96 | 91 | 80 | 67 | 39 | 16 | 56 |
| C-H1 | 45 | 11 | 44 | 76 | 88 | 96 | 94 | 79 | 69 | 60 | 37 | 14 | 59 |
| H1-H2 | 3.4 | 28 | 60 | 92 | 96 | 88 | 80 | 76 | 68 | 52 | 40 | 16 | 56 |


### 1.5 Daily levels by weekday

**daily floor: % touched by weekday (NQ | ES | GC)**

| level | Mon | Tue | Wed | Thu | Fri |
|---|---|---|---|---|---|
| R2 | 18 / 14 / 16 | 19 / 18 / 17 | 18 / 16 / 19 | 17 / 17 / 18 | 14 / 16 / 20 |
| R1 | 47 / 46 / 37 | 50 / 47 / 42 | 48 / 48 / 45 | 46 / 46 / 42 | 43 / 44 / 44 |
| PP | 69 / 68 / 69 | 77 / 80 / 80 | 78 / 79 / 79 | 75 / 77 / 77 | 73 / 74 / 80 |
| S1 | 40 / 37 / 39 | 42 / 44 / 44 | 42 / 41 / 41 | 43 / 45 / 44 | 40 / 39 / 37 |
| S2 | 17 / 16 / 17 | 19 / 22 / 20 | 18 / 18 / 18 | 20 / 20 / 17 | 15 / 16 / 15 |


**daily camarilla: % touched by weekday (NQ | ES | GC)**

| level | Mon | Tue | Wed | Thu | Fri |
|---|---|---|---|---|---|
| H4 | 40 / 37 / 32 | 40 / 39 / 38 | 41 / 42 / 42 | 40 / 40 / 38 | 35 / 37 / 39 |
| H3 | 69 / 65 / 57 | 68 / 68 / 68 | 69 / 70 / 67 | 68 / 68 / 65 | 63 / 63 / 67 |
| C | 85 / 83 / 88 | 98 / 98 / 98 | 97 / 97 / 99 | 97 / 97 / 99 | 97 / 97 / 99 |
| L3 | 60 / 57 / 62 | 65 / 68 / 65 | 64 / 65 / 64 | 65 / 67 / 63 | 62 / 63 / 60 |
| L4 | 37 / 34 / 37 | 40 / 43 / 40 | 40 / 39 / 37 | 39 / 42 / 41 | 36 / 37 / 34 |

Monday is the outlier: its levels come from Friday and the weekend gap opens it further from them (Camarilla C,
Friday's close, is touched on 85% of Mondays vs 97-99% of other days; floor PP 69% vs 73-80%).

### 1.6 When the levels are first touched

From `results/timing_day.csv` (share of first touches per hour and session, P(touched later | not touched by
20:00 / 03:00 / 08:00 / 09:30 / 12:00 / 14:00 / 16:00)), `results/timing_week.csv` (weekday of first touch, P(touched later |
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

### 1.7 RTH touch rates by condition

Touch rates of the daily levels in RTH only (09:30-16:00 ET), split by what is already known at the 09:30 open.
Overnight = 18:00-09:30. Touched in RTH = the RTH high is at or above the level and the RTH low at or below it,
whichever side of the open the level is on. Days without a full RTH (early closes) are left out: NQ 3,906, ES 3,585,
GC 2,977 days. "Prior day" is the prior futures day (18:00-17:00), the one the levels are calculated from. Overnight
move = 09:30 open minus 18:00 open, in units of the prior day's range. Gold's RTH is not its main session, so its
RTH touch rates are lower throughout. ES and GC tables, 2023+ and the remaining levels: `results/cond_*.csv`,
`results/cond_summary.txt`.

**1. floor: % touched in RTH, if touched overnight / if not (all years)**

| level | NQ: ON touched | RTH if ON | RTH if not | ES: ON | if ON | if not | GC: ON | if ON | if not |
|---|---|---|---|---|---|---|---|---|---|
| R3 | 0.6 | 60 | 4.0 | 0.8 | 69 | 3.6 | 3.6 | 60 | 4.2 |
| R2 | 3.8 | 72 | 13 | 4.5 | 67 | 12 | 12 | 54 | 7.6 |
| R1 | 22 | 70 | 30 | 23 | 69 | 29 | 32 | 52 | 15 |
| PP | 57 | 69 | 40 | 61 | 67 | 38 | 71 | 51 | 22 |
| S1 | 20 | 67 | 26 | 22 | 68 | 25 | 31 | 49 | 15 |
| S2 | 5.5 | 72 | 13 | 6.2 | 72 | 13 | 11 | 51 | 7.1 |
| S3 | 1.3 | 70 | 6.6 | 1.8 | 67 | 6.2 | 3.6 | 50 | 4.2 |

**1. camarilla: % touched in RTH, if touched overnight / if not (all years)**

| level | NQ: ON touched | RTH if ON | RTH if not | ES: ON | if ON | if not | GC: ON | if ON | if not |
|---|---|---|---|---|---|---|---|---|---|
| H4 | 16 | 73 | 27 | 17 | 68 | 26 | 27 | 52 | 15 |
| H3 | 45 | 69 | 40 | 47 | 68 | 37 | 56 | 52 | 21 |
| H2 | 62 | 69 | 43 | 62 | 68 | 39 | 70 | 50 | 22 |
| H1 | 78 | 68 | 45 | 79 | 66 | 42 | 86 | 47 | 24 |
| C | 91 | 66 | 44 | 91 | 64 | 39 | 96 | 46 | 17 |
| L1 | 74 | 68 | 43 | 77 | 66 | 40 | 84 | 47 | 23 |
| L2 | 55 | 69 | 41 | 59 | 66 | 40 | 68 | 48 | 23 |
| L3 | 41 | 69 | 39 | 45 | 67 | 35 | 54 | 49 | 20 |
| L4 | 16 | 68 | 26 | 19 | 66 | 25 | 28 | 50 | 14 |

**2. overnight move, 18:00 open to 09:30 open, in prior-day ranges (floor, NQ, % touched in RTH)**

| overnight | % of days | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|---|
| up > 0.25 range | 25 | 13 | 38 | 70 | 43 | 17 | 7.3 | 2.1 |
| up < 0.25 range | 31 | 2.0 | 12 | 42 | 61 | 23 | 7.4 | 2.5 |
| down < 0.25 range | 24 | 0.8 | 4.6 | 22 | 71 | 40 | 13 | 5.0 |
| down > 0.25 range | 19 | 0.9 | 4.2 | 14 | 49 | 69 | 46 | 25 |

**2. overnight move, 18:00 open to 09:30 open, in prior-day ranges (camarilla, NQ, % touched in RTH)**

| overnight | % of days | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|---|---|---|---|---|
| up > 0.25 range | 25 | 68 | 67 | 58 | 51 | 43 | 36 | 32 | 26 | 16 |
| up < 0.25 range | 31 | 33 | 71 | 83 | 85 | 80 | 66 | 53 | 43 | 21 |
| down < 0.25 range | 24 | 16 | 38 | 53 | 68 | 83 | 90 | 85 | 73 | 37 |
| down > 0.25 range | 19 | 12 | 23 | 30 | 36 | 44 | 52 | 59 | 69 | 70 |

**3. RTH open vs prior week's high / low (floor, NQ, % touched in RTH)**

| RTH open | % of days | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|---|
| above high | 26 | 7.6 | 24 | 51 | 52 | 25 | 8.6 | 4.4 |
| upper half | 38 | 4.4 | 15 | 39 | 59 | 36 | 16 | 7.4 |
| lower half | 24 | 2.8 | 12 | 34 | 58 | 39 | 20 | 9.4 |
| below low | 12 | 0.9 | 5.9 | 23 | 53 | 42 | 25 | 10 |

**3. RTH open vs prior week's high / low (camarilla, NQ, % touched in RTH)**

| RTH open | % of days | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|---|---|---|---|---|
| above high | 26 | 41 | 59 | 65 | 65 | 64 | 60 | 51 | 44 | 26 |
| upper half | 38 | 33 | 52 | 59 | 64 | 67 | 63 | 59 | 53 | 34 |
| lower half | 24 | 31 | 52 | 57 | 60 | 62 | 60 | 56 | 52 | 36 |
| below low | 12 | 26 | 44 | 55 | 60 | 62 | 59 | 55 | 53 | 38 |

**4. RTH open between which daily levels (floor, NQ, % touched in RTH)**

| RTH open | % of days | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|---|
| R1-R2 | 10 | 17 | 58 | 74 | 31 | 14 | 4.7 | 1.3 |
| PP-R1 | 49 | 2.9 | 15 | 49 | 59 | 21 | 6.2 | 2.4 |
| S1-PP | 31 | 0.5 | 4.1 | 21 | 69 | 53 | 20 | 7.1 |
| S2-S1 | 6.8 | 1.1 | 3.0 | 12 | 38 | 79 | 66 | 29 |
| S3-S2 | 2.2 | 0.0 | 2.4 | 9.4 | 18 | 38 | 82 | 64 |

**4. RTH open between which daily levels (camarilla, NQ, % touched in RTH)**

| RTH open | % of days | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|---|---|---|---|---|
| H4-H5 | 7.1 | 76 | 43 | 39 | 34 | 32 | 27 | 24 | 20 | 13 |
| H3-H4 | 16 | 71 | 76 | 64 | 55 | 46 | 38 | 33 | 28 | 17 |
| H2-H3 | 9.3 | 44 | 90 | 92 | 77 | 66 | 55 | 44 | 34 | 19 |
| H1-H2 | 11 | 34 | 75 | 92 | 91 | 79 | 62 | 51 | 41 | 18 |
| C-H1 | 12 | 25 | 60 | 75 | 90 | 92 | 75 | 59 | 47 | 23 |
| L1-C | 11 | 17 | 42 | 58 | 75 | 92 | 94 | 75 | 61 | 31 |
| L2-L1 | 8.0 | 15 | 36 | 49 | 64 | 82 | 95 | 92 | 77 | 38 |
| L3-L2 | 6.9 | 13 | 33 | 46 | 58 | 72 | 81 | 93 | 88 | 46 |
| L4-L3 | 10 | 13 | 29 | 37 | 46 | 54 | 65 | 75 | 86 | 73 |
| L5-L4 | 6.0 | 9.3 | 17 | 22 | 27 | 32 | 38 | 45 | 56 | 78 |
| <L5 | 2.2 | 6.9 | 8.1 | 10 | 11 | 14 | 18 | 20 | 22 | 43 |

**5. RTH open vs prior day's high / low (floor, NQ, % touched in RTH)**

| RTH open | % of days | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|---|
| above high | 20 | 14 | 44 | 67 | 31 | 14 | 4.7 | 1.8 |
| upper half | 40 | 2.5 | 12 | 44 | 66 | 24 | 6.8 | 2.8 |
| lower half | 28 | 1.1 | 5.1 | 23 | 72 | 51 | 20 | 7.7 |
| below low | 12 | 1.1 | 2.5 | 12 | 31 | 67 | 57 | 31 |

**5. RTH open vs prior day's high / low (camarilla, NQ, % touched in RTH)**

| RTH open | % of days | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|---|---|---|---|---|
| above high | 20 | 58 | 63 | 64 | 57 | 49 | 41 | 34 | 27 | 16 |
| upper half | 40 | 34 | 57 | 64 | 70 | 73 | 68 | 59 | 51 | 26 |
| lower half | 28 | 26 | 52 | 61 | 68 | 72 | 71 | 68 | 64 | 42 |
| below low | 12 | 12 | 23 | 30 | 36 | 44 | 52 | 57 | 61 | 64 |

Overall NQ RTH touch rates for reference: PP 56, R1 / S1 39 / 35, R2 / S2 15 / 16; Camarilla H3 / L3 53 / 51,
H4 / L4 34 / 33. ES is within a few points of NQ in every table.

## 2. Checks of the earlier work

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
(appendix). Its one positive result, the prior close on NQ holding more than a level at the same distance (+3.7 points,
z 4.6, in implied-move units), comes out weaker here in prior-range units: +1.5 points, z 1.8 (dev +0.9, oot +3.4).

## Appendix: reaction after a touch, compared with arbitrary levels

Kept for completeness, since it was run while checking the Volatility Adjusted Pivots study's conclusion
(`events.py`, `analysis.py`; `results/touch_hold.csv`, `reaction*.csv`, `camarilla.csv`, `confluence.csv`). It
asks whether price behaves differently at a pivot than at a non-pivot level the same distance from the open.

1. **Touch and hold vs distance** (`touch_hold.csv`): is a pivot reached, and does the period close back on the
   open's side of it, more often than a level at the same distance from the open?
2. **Reaction after the first touch** (`reaction.csv`, `reaction_pooled.csv`): from the bar after the first touch,
   does price move 0.10 (or 0.25) prior ranges back toward the open before it moves the same distance through?
   Compared with touches of **placebo grids** (every pivot moved 25 / 50 / 61.8 / 75% of the way to the next one,
   which is also where the indicator's inter-pivot golden zones sit) at the same distance from the open.
   Also: does price reach the next pivot back before the next pivot out, vs a random walk over those distances.
3. **The classic Camarilla plays** (`camarilla.csv`): H3 / L3 fade (back to H2 / L2 before H4 / L4) and H4 / L4
   breakout (on to H5 / L5 before back to H3 / L3).

Result: at a pivot, price behaves as it does at a non-pivot level the same distance away, for every type, period
and market (e.g. daily floor: after the first touch, price comes back 0.10 prior ranges before going 0.10 further on
50.5% of touches; placebo grids 50.3-51.4%). The detailed numbers are in `results/summary.txt`.
