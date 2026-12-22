# Floor and Camarilla pivots: daily and weekly, NQ / ES / GC

```bash
python3 research/scripts/build_15y.py        # 1-minute NQ / ES / GC to 2026-12-09 (~30 s, once)
python3 research/pivots/validate_prior.py    # checks of the earlier pivot work (~1 min)
python3 research/pivots/descriptive.py      # descriptive tables -> results/desc_*.csv, desc_summary.txt
python3 research/pivots/conditional.py      # RTH touch rates by condition -> results/cond_*.csv, cond_summary.txt
python3 research/pivots/rth_paths.py        # RTH furthest level and moves after a touch -> results/rth_*.csv
python3 research/pivots/rth_timing.py       # time of day the furthest RTH level is reached -> results/rth_furthest_time.csv
python3 research/pivots/weekly_timing.py     # furthest weekly level and when in the week it is reached -> results/weekly_*.csv
python3 research/pivots/weekly_conditional.py  # weekly touch rates by condition -> results/wcond_*.csv, wcond_summary.txt
python3 research/pivots/weekly_paths.py      # weekly furthest level and moves after a touch, Tue-Fri -> results/weekly_tf_*.csv
python3 research/pivots/weekly_tf_timing.py  # when the furthest Tue-Fri weekly level is reached -> results/weekly_tf_time.csv
python3 research/pivots/pdhl_sweeps.py       # prior day high / low: taken, swept, overnight vs RTH, how many times -> results/pdhl_*.csv
python3 research/pivots/pwhl_sweeps.py       # prior week high / low -> results/pwhl_*.csv
python3 research/pivots/levels_playbook.py   # if this, then that, for every level -> results/play_*.csv
python3 research/pivots/overnight_range.py   # overnight range size and the RTH pivots -> results/onr_*.csv
node research/pivots/cards/make_cards.js     # share cards -> cards/<symbol>/*.png
python3 research/pivots/events.py            # one row per period x level (~1 min, not committed)
python3 research/pivots/analysis.py          # tables -> results/*.csv and results/summary.txt
```

Data: 1-minute NQ 2010-06 / ES 2011-12 / GC 2013-08 to 2026-12-09 (topped up from NinjaTrader in Dec 2026, see
`DATA.md`). Day = futures day 18:00-17:00 ET; week = Sunday 18:00 - Friday 17:00. Levels come from the prior
day / week, as TradingView draws them. Periods that straddle a contract roll are dropped (levels from the old
contract, prices from the new), as are holiday sessions (< 1,000 bars). Fit period (dev) = to 2022, check period
(oot) = 2023-01 to 2026-12. Code: `core.py` (periods, rolls, formulas), `descriptive.py`, `conditional.py`, `rth_paths.py`, `rth_timing.py`, `weekly_timing.py`, `weekly_conditional.py`, `weekly_paths.py`, `weekly_tf_timing.py`, `pdhl_sweeps.py`, `pwhl_sweeps.py`, `levels_playbook.py`, `overnight_range.py`, `events.py`, `analysis.py`.

## 1. Descriptive statistics

Plain frequencies: how often each level trades, where the period closes relative to the levels, when the first
touch happens, RTH touch rates by condition (1.7), the furthest level
reached in RTH (1.8) where price went after an RTH touch (1.9) the time of day the furthest level is reached (1.10) and the
same for weekly levels (1.11), weekly touch rates by condition (1.12), and the weekly furthest level and
after-touch moves by condition (1.13), when that furthest level is reached (1.14), the prior day's high / low (1.15), the prior week's high / low (1.16), and an if-then playbook for every level (1.17), and overnight range size vs the pivots RTH reaches (1.18). Whole futures day (18:00-17:00 ET) or week, not just RTH. Definitions:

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

### 1.8 Furthest level reached in RTH, by condition

`rth_paths.py`; same days and conditions as 1.7. On each side of the 09:30 open, the furthest level is the last
level RTH touched before stopping short of the next one: above the open, the furthest level the RTH high reached;
below it, the furthest level the RTH low reached. A day has at most one furthest level on each side. "None above"
means RTH did not reach any level above the open (or there was none, e.g. an open below L5 for "none below").
Each row's levels plus "none" add to 100% on each side. ES, GC and 2023+: `results/rth_furthest.csv`,
`results/rth_paths_summary.txt`.

**floor, NQ: % of days each level was the furthest reached in RTH**

| RTH open | % of days | none above | R3 | R2 | R1 | PP | S1 | S2 | S3 | none below |
|---|---|---|---|---|---|---|---|---|---|---|
| All days | 100 | 41 | 4.0 | 11 | 27 | 37 | 22 | 10 | 6.1 | 40 |
| Overnight: up > 0.25 range | 25 | 34 | 12 | 27 | 45 | 26 | 9.4 | 5.2 | 1.7 | 39 |
| Overnight: up < 0.25 | 31 | 46 | 2.0 | 10 | 30 | 40 | 16 | 4.8 | 2.2 | 50 |
| Overnight: down < 0.25 | 24 | 52 | 0.8 | 3.9 | 17 | 47 | 27 | 7.9 | 4.4 | 38 |
| Overnight: down > 0.25 range | 19 | 29 | 0.9 | 3.3 | 10 | 35 | 41 | 26 | 20 | 30 |
| vs prior week: above high | 26 | 41 | 6.9 | 17 | 34 | 33 | 17 | 4.1 | 3.3 | 42 |
| vs prior week: upper half | 38 | 42 | 4.2 | 11 | 27 | 38 | 22 | 9.4 | 5.8 | 38 |
| vs prior week: lower half | 24 | 39 | 2.8 | 9.1 | 24 | 39 | 25 | 12 | 8.1 | 42 |
| vs prior week: below low | 12 | 38 | 0.9 | 5.0 | 17 | 40 | 28 | 17 | 8.7 | 44 |
| vs prior day: above high | 20 | 36 | 13 | 31 | 40 | 17 | 9.2 | 2.9 | 1.4 | 47 |
| vs prior day: upper half | 40 | 53 | 2.4 | 10 | 31 | 43 | 17 | 4.0 | 2.5 | 37 |
| vs prior day: lower half | 28 | 30 | 1.1 | 4.0 | 18 | 51 | 30 | 13 | 6.8 | 45 |
| vs prior day: below low | 12 | 36 | 1.1 | 1.5 | 10 | 19 | 40 | 33 | 24 | 30 |
| Open between: R1-R2 | 10 | 42 | 16 | 41 | 42 | 18 | 9.2 | 3.4 | 0.8 | 26 |
| Open between: PP-R1 | 49 | 51 | 2.9 | 12 | 34 | 38 | 15 | 3.7 | 2.2 | 41 |
| Open between: S1-PP | 31 | 31 | 0.5 | 3.6 | 17 | 48 | 34 | 13 | 6.2 | 47 |
| Open between: S2-S1 | 6.8 | 21 | 1.1 | 1.9 | 8.6 | 26 | 41 | 37 | 25 | 34 |
| Open between: S3-S2 | 2.2 | 18 | 0.0 | 2.4 | 7.1 | 8.2 | 20 | 45 | 49 | 36 |

**floor, NQ: % of days the level was the furthest / % of its RTH touches where it was the furthest, by the level's own overnight touch**

| | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|
| all days | 4.0 / 93 | 11 / 74 | 27 / 69 | 37 / 66 | 22 / 64 | 10 / 60 | 6.1 / 82 |
| touched overnight | 40 / 67 | 37 / 52 | 40 / 58 | 44 / 65 | 37 / 56 | 38 / 53 | 40 / 57 |
| not touched overnight | 3.8 / 95 | 10 / 79 | 23 / 76 | 27 / 68 | 18 / 68 | 8.0 / 62 | 5.6 / 86 |

**camarilla, NQ: % of days each level was the furthest reached in RTH**

| RTH open | % of days | none above | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | none below |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| All days | 100 | 16 | 22 | 23 | 12 | 11 | 12 | 10 | 9.3 | 20 | 19 | 17 |
| Overnight: up > 0.25 range | 25 | 32 | 38 | 14 | 7.7 | 8.1 | 6.5 | 4.9 | 5.5 | 10 | 10 | 23 |
| Overnight: up < 0.25 | 31 | 9.4 | 25 | 37 | 16 | 13 | 16 | 13 | 10 | 22 | 15 | 8.8 |
| Overnight: down < 0.25 | 24 | 7.6 | 12 | 23 | 15 | 15 | 16 | 14 | 14 | 35 | 23 | 8.9 |
| Overnight: down > 0.25 range | 19 | 18 | 9.0 | 11 | 6.9 | 6.6 | 7.4 | 9.0 | 7.4 | 13 | 33 | 32 |
| vs prior week: above high | 26 | 20 | 26 | 22 | 13 | 12 | 11 | 12 | 8.3 | 17 | 17 | 15 |
| vs prior week: upper half | 38 | 15 | 21 | 24 | 11 | 11 | 13 | 10 | 9.5 | 21 | 19 | 17 |
| vs prior week: lower half | 24 | 15 | 20 | 25 | 10 | 9.4 | 11 | 11 | 10 | 21 | 20 | 17 |
| vs prior week: below low | 12 | 13 | 22 | 19 | 16 | 11 | 12 | 10 | 8.2 | 21 | 21 | 21 |
| vs prior day: above high | 20 | 30 | 34 | 17 | 11 | 8.7 | 8.4 | 7.0 | 6.8 | 11 | 10 | 21 |
| vs prior day: upper half | 40 | 13 | 22 | 27 | 13 | 13 | 14 | 12 | 10 | 23 | 17 | 13 |
| vs prior day: lower half | 28 | 11 | 19 | 25 | 13 | 12 | 12 | 11 | 11 | 26 | 24 | 12 |
| vs prior day: below low | 12 | 18 | 8.7 | 11 | 7.2 | 5.7 | 8.3 | 8.7 | 6.8 | 13 | 30 | 35 |
| Open between: H4-H5 | 7.1 | 39 | 33 | 4.0 | 5.1 | 2.5 | 5.1 | 3.3 | 3.3 | 7.6 | 8.0 | 24 |
| Open between: H3-H4 | 16 | 29 | 45 | 12 | 9.2 | 10 | 7.3 | 5.0 | 5.6 | 11 | 11 | 24 |
| Open between: H2-H3 | 9.3 | 10 | 32 | 46 | 15 | 11 | 11 | 11 | 9.1 | 15 | 12 | 7.7 |
| Open between: H1-H2 | 11 | 8.1 | 24 | 41 | 17 | 12 | 17 | 11 | 9.2 | 23 | 13 | 9.2 |
| Open between: C-H1 | 12 | 10 | 20 | 34 | 16 | 15 | 18 | 16 | 11 | 25 | 16 | 7.9 |
| Open between: L1-C | 11 | 8.4 | 14 | 25 | 16 | 17 | 16 | 19 | 14 | 30 | 22 | 5.9 |
| Open between: L2-L1 | 8.0 | 5.5 | 12 | 21 | 13 | 15 | 18 | 13 | 15 | 39 | 23 | 8.0 |
| Open between: L3-L2 | 6.9 | 7.1 | 9.0 | 19 | 13 | 12 | 14 | 10 | 12 | 42 | 29 | 12 |
| Open between: L4-L3 | 10 | 14 | 11 | 15 | 8.8 | 8.8 | 8.1 | 11 | 10 | 11 | 42 | 27 |
| Open between: L5-L4 | 6.0 | 22 | 5.9 | 7.6 | 5.5 | 4.7 | 5.1 | 5.9 | 6.8 | 11 | 22 | 26 |
| Open between: <L5 | 2.2 | 26 | 2.3 | 1.1 | 2.3 | 1.1 | 2.3 | 4.6 | 1.1 | 2.3 | 21 | 100 |

**camarilla, NQ: % of days the level was the furthest / % of its RTH touches where it was the furthest, by the level's own overnight touch**

| | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|---|---|---|---|
| all days | 22 / 65 | 23 / 43 | 12 / 20 | 11 / 18 | 12 / 18 | 10 / 17 | 9.3 / 16 | 20 / 40 | 19 / 58 |
| touched overnight | 34 / 47 | 21 / 31 | 12 / 17 | 11 / 16 | 12 / 18 | 11 / 16 | 9.4 / 14 | 20 / 29 | 28 / 41 |
| not touched overnight | 20 / 74 | 24 / 61 | 12 / 28 | 11 / 24 | 9.0 / 20 | 8.5 / 20 | 9.2 / 22 | 20 / 52 | 17 / 66 |

The R3 / S3 "touched overnight" cells rest on few days (NQ: 23 and 51).

### 1.9 After the first RTH touch of a level

For each level, from its first touch in RTH to 16:00:

- **next out / next back**: the next level away from the open / toward it (for PP above the open: R1 / S1; for H3:
  H4 / H2). The two are not the same distance away: for Camarilla H3 the next level out (H4) is 3x as far as the
  next level back (H2), and for L3 / H3 / L4 / H4 and the outermost floor levels the gaps differ too. So "next out
  first" is not 50% even for a random price path; the move-through / move-back columns compare the two sides directly.
- **reached next out / back**: at any time before 16:00; **next out first / next back first / neither**: which came
  first after the touch (a touch bar that already reaches the next level out counts as out first).
- **RTH close beyond**: RTH close on the far side of the level from the open.
- **move through / move back**: the largest move beyond the level after the touch, and the largest move back
  from it, in prior-day ranges (median and 75th percentile).
- **was the furthest**: no further level out was touched afterwards (same as 1.8's "% of its RTH touches").

Splits by every condition, for ES and GC and for 2023+: `results/rth_after.csv` (condition `touch_session` = the
time of the first touch, an extra split for this part).

**floor, NQ: after the first RTH touch (moves in prior-day ranges)**

| level | RTH touches | reached next out | reached next back | next out first | next back first | neither | RTH close beyond | move through: median / p75 | move back: median / p75 | was the furthest |
|---|---|---|---|---|---|---|---|---|---|---|
| R3 | 170 | 7.1 | 19 | 6.5 | 19 | 75 | 61 | 0.25 / 0.52 | 0.15 / 0.40 | 93 |
| R2 | 601 | 26 | 25 | 24 | 23 | 53 | 59 | 0.26 / 0.55 | 0.18 / 0.45 | 74 |
| R1 | 1,515 | 31 | 27 | 29 | 24 | 47 | 55 | 0.28 / 0.56 | 0.25 / 0.52 | 69 |
| PP | 2,196 | 34 | 25 | 33 | 23 | 45 | 49 | 0.30 / 0.59 | 0.29 / 0.52 | 66 |
| S1 | 1,348 | 36 | 34 | 34 | 30 | 36 | 48 | 0.35 / 0.67 | 0.33 / 0.61 | 64 |
| S2 | 632 | 40 | 39 | 37 | 34 | 29 | 47 | 0.39 / 0.73 | 0.36 / 0.75 | 60 |
| S3 | 288 | 18 | 39 | 16 | 37 | 47 | 48 | 0.38 / 0.78 | 0.38 / 0.77 | 82 |

**floor, NQ: % of first RTH touches where the next level out came before the next level back, by condition (- = fewer than 30 touches)**

| condition | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|
| All touches | 6.5 | 24 | 29 | 33 | 34 | 37 | 16 |
| Level touched overnight: yes | - | 41 | 39 | 33 | 39 | 44 | 34 |
| Level touched overnight: no | 4.5 | 20 | 23 | 32 | 30 | 35 | 14 |
| Touched at: 09:30-10:30 | 16 | 35 | 37 | 37 | 41 | 48 | 29 |
| Touched at: 10:30-12:00 | 13 | 19 | 22 | 27 | 35 | 37 | 18 |
| Touched at: 12:00-14:00 | 0.0 | 19 | 19 | 21 | 21 | 31 | 9.1 |
| Touched at: 14:00-16:00 | 0.0 | 7.7 | 9.2 | 14 | 12 | 14 | 1.7 |
| Overnight: up > 0.25 range | 8.3 | 28 | 33 | 38 | 42 | 25 | - |
| Overnight: up < 0.25 | - | 15 | 28 | 34 | 31 | 33 | 10 |
| Overnight: down < 0.25 | - | 16 | 19 | 32 | 30 | 35 | 11 |
| Overnight: down > 0.25 range | - | 19 | 28 | 25 | 36 | 42 | 18 |
| vs prior week: above high | 8.7 | 26 | 32 | 35 | 29 | 49 | 22 |
| vs prior week: upper half | 5.2 | 24 | 28 | 33 | 34 | 39 | 21 |
| vs prior week: lower half | - | 22 | 28 | 31 | 35 | 40 | 12 |
| vs prior week: below low | - | - | 24 | 25 | 33 | 28 | 16 |
| vs prior day: above high | 8.0 | 26 | 37 | 43 | 31 | 32 | - |
| vs prior day: upper half | 5.0 | 20 | 28 | 33 | 27 | 39 | 11 |
| vs prior day: lower half | - | 22 | 19 | 28 | 37 | 37 | 10 |
| vs prior day: below low | - | - | 19 | 36 | 37 | 38 | 21 |

**camarilla, NQ: after the first RTH touch (moves in prior-day ranges)**

| level | RTH touches | reached next out | reached next back | next out first | next back first | neither | RTH close beyond | move through: median / p75 | move back: median / p75 | was the furthest |
|---|---|---|---|---|---|---|---|---|---|---|
| H4 | 1,320 | 35 | 41 | 31 | 37 | 33 | 55 | 0.28 / 0.57 | 0.22 / 0.53 | 65 |
| H3 | 2,056 | 57 | 69 | 38 | 56 | 6.1 | 54 | 0.28 / 0.55 | 0.27 / 0.53 | 43 |
| H2 | 2,315 | 80 | 81 | 48 | 50 | 1.9 | 52 | 0.28 / 0.54 | 0.28 / 0.52 | 20 |
| H1 | 2,453 | 82 | 83 | 49 | 49 | 1.6 | 52 | 0.29 / 0.54 | 0.28 / 0.52 | 18 |
| C | 2,498 | 82 | 85 | 47 | 52 | 1.2 | 49 | 0.28 / 0.56 | 0.29 / 0.52 | 18 |
| L1 | 2,401 | 83 | 84 | 50 | 50 | 0.7 | 49 | 0.30 / 0.57 | 0.29 / 0.51 | 17 |
| L2 | 2,199 | 84 | 84 | 50 | 50 | 0.9 | 49 | 0.32 / 0.61 | 0.30 / 0.53 | 16 |
| L3 | 1,987 | 60 | 77 | 36 | 61 | 2.9 | 48 | 0.31 / 0.62 | 0.31 / 0.55 | 40 |
| L4 | 1,292 | 42 | 55 | 34 | 48 | 18 | 47 | 0.34 / 0.69 | 0.34 / 0.64 | 58 |

**camarilla, NQ: % of first RTH touches where the next level out came before the next level back, by condition (- = fewer than 30 touches)**

| condition | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 |
|---|---|---|---|---|---|---|---|---|---|
| All touches | 31 | 38 | 48 | 49 | 47 | 50 | 50 | 36 | 34 |
| Level touched overnight: yes | 46 | 50 | 49 | 50 | 47 | 50 | 51 | 48 | 46 |
| Level touched overnight: no | 23 | 22 | 45 | 46 | 51 | 50 | 47 | 22 | 27 |
| Touched at: 09:30-10:30 | 41 | 43 | 49 | 50 | 47 | 50 | 50 | 39 | 40 |
| Touched at: 10:30-12:00 | 24 | 30 | 50 | 52 | 46 | 49 | 50 | 36 | 33 |
| Touched at: 12:00-14:00 | 16 | 33 | 39 | 49 | 41 | 45 | 49 | 28 | 27 |
| Touched at: 14:00-16:00 | 7.4 | 20 | 37 | 41 | 48 | 54 | 44 | 23 | 15 |
| Overnight: up > 0.25 range | 40 | 69 | 52 | 52 | 50 | 54 | 49 | 26 | 30 |
| Overnight: up < 0.25 | 23 | 25 | 47 | 50 | 47 | 48 | 50 | 24 | 25 |
| Overnight: down < 0.25 | 16 | 19 | 46 | 47 | 45 | 50 | 49 | 25 | 32 |
| Overnight: down > 0.25 range | 19 | 25 | 44 | 49 | 45 | 50 | 50 | 67 | 41 |
| vs prior week: above high | 31 | 44 | 45 | 47 | 46 | 47 | 49 | 34 | 30 |
| vs prior week: upper half | 33 | 37 | 51 | 51 | 46 | 50 | 49 | 36 | 34 |
| vs prior week: lower half | 30 | 33 | 49 | 51 | 50 | 51 | 49 | 37 | 36 |
| vs prior week: below low | 15 | 35 | 45 | 47 | 45 | 45 | 53 | 38 | 37 |
| vs prior day: above high | 37 | 60 | 50 | 53 | 51 | 52 | 48 | 25 | 29 |
| vs prior day: upper half | 31 | 35 | 47 | 48 | 44 | 49 | 50 | 27 | 29 |
| vs prior day: lower half | 20 | 28 | 48 | 50 | 48 | 49 | 49 | 38 | 34 |
| vs prior day: below low | 24 | 24 | 45 | 49 | 49 | 54 | 51 | 63 | 42 |

### 1.10 When the furthest RTH level is reached

`rth_timing.py`. The furthest level on each side of the open as in 1.8; its time is that of its first touch in RTH
(half-hour columns = share of those touches starting in that half hour; 09:30 = 09:30-09:59). The RTH high / low is
given for comparison; it can come later than the furthest level, out beyond it. NQ first, then ES and GC. A level that is already at the
open's doorstep is touched in the first minutes, which is much of the 09:30 column. 2023+, half-hour columns by
condition and per side: `results/rth_furthest_time.csv`, `results/rth_timing_summary.txt`.

**NQ: share of furthest-level touches (and of the RTH high / low) in each half hour, %**

| | days | median | 09:30 | 10:00 | 10:30 | 11:00 | 11:30 | 12:00 | 12:30 | 13:00 | 13:30 | 14:00 | 14:30 | 15:00 | 15:30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| floor furthest level, either side | 4,626 | 10:32 | 35 | 13 | 9.0 | 6.3 | 4.8 | 4.3 | 2.9 | 3.4 | 3.4 | 3.6 | 3.9 | 4.7 | 5.2 |
| camarilla furthest level, either side | 6,509 | 10:26 | 37 | 14 | 7.9 | 6.4 | 5.0 | 3.9 | 3.1 | 3.2 | 3.1 | 3.8 | 3.1 | 4.0 | 5.4 |
| RTH high (for reference) | 3,906 | 11:41 | 28 | 8.9 | 6.3 | 5.1 | 3.7 | 3.5 | 2.9 | 3.1 | 3.2 | 3.8 | 5.1 | 6.4 | 20 |
| RTH low (for reference) | 3,906 | 10:49 | 33 | 12 | 7.2 | 4.9 | 4.7 | 3.5 | 3.0 | 2.7 | 3.2 | 4.1 | 4.0 | 4.8 | 13 |

**floor, NQ: when the furthest level is first touched, by which level it was (either side of the open)**

| furthest level | days | median time | % by 10:00 | by 10:30 | by 11:00 | by 12:00 | by 14:00 |
|---|---|---|---|---|---|---|---|
| R3 | 158 | 12:50 | 13 | 23 | 32 | 40 | 63 |
| R2 | 446 | 11:26 | 22 | 35 | 42 | 58 | 76 |
| R1 | 1,045 | 10:26 | 38 | 52 | 60 | 71 | 84 |
| PP | 1,443 | 10:01 | 49 | 63 | 72 | 81 | 90 |
| S1 | 857 | 10:37 | 33 | 47 | 57 | 67 | 82 |
| S2 | 378 | 11:08 | 25 | 35 | 46 | 59 | 77 |
| S3 | 237 | 11:50 | 16 | 27 | 40 | 51 | 76 |

**camarilla, NQ: when the furthest level is first touched, by which level it was (either side of the open)**

| furthest level | days | median time | % by 10:00 | by 10:30 | by 11:00 | by 12:00 | by 14:00 |
|---|---|---|---|---|---|---|---|
| H4 | 860 | 10:44 | 32 | 46 | 53 | 67 | 83 |
| H3 | 884 | 10:12 | 43 | 55 | 64 | 75 | 86 |
| H2 | 466 | 10:22 | 40 | 52 | 61 | 71 | 83 |
| H1 | 431 | 10:07 | 45 | 60 | 68 | 77 | 86 |
| C | 459 | 10:00 | 50 | 63 | 67 | 79 | 90 |
| L1 | 409 | 10:03 | 47 | 62 | 69 | 77 | 89 |
| L2 | 362 | 10:16 | 41 | 55 | 62 | 71 | 82 |
| L3 | 787 | 10:19 | 38 | 54 | 61 | 70 | 83 |
| L4 | 745 | 10:47 | 30 | 44 | 54 | 67 | 82 |

**floor, NQ: when the furthest level above / below the open is first touched, by condition (median time; % by 10:30; % by 12:00)**

| condition | above the open: median | by 10:30 | by 12:00 | below the open: median | by 10:30 | by 12:00 |
|---|---|---|---|---|---|---|
| All days | 10:32 | 49 | 69 | 10:32 | 49 | 69 |
| Furthest level touched overnight: yes | 09:41 | 73 | 87 | 09:43 | 76 | 89 |
| Furthest level touched overnight: no | 11:21 | 34 | 58 | 11:32 | 31 | 55 |
| Overnight: up > 0.25 range | 10:15 | 55 | 72 | 10:27 | 51 | 70 |
| Overnight: up < 0.25 | 10:56 | 41 | 65 | 10:49 | 44 | 66 |
| Overnight: down < 0.25 | 10:35 | 47 | 67 | 10:38 | 46 | 66 |
| Overnight: down > 0.25 range | 10:28 | 52 | 71 | 10:14 | 54 | 72 |
| vs prior week: above high | 10:28 | 51 | 71 | 10:32 | 49 | 68 |
| vs prior week: upper half | 10:29 | 50 | 69 | 10:28 | 50 | 71 |
| vs prior week: lower half | 10:33 | 48 | 68 | 10:31 | 48 | 68 |
| vs prior week: below low | 10:28 | 51 | 72 | 10:36 | 46 | 69 |
| vs prior day: above high | 10:24 | 52 | 71 | 10:40 | 46 | 67 |
| vs prior day: upper half | 10:41 | 46 | 67 | 10:32 | 49 | 69 |
| vs prior day: lower half | 10:29 | 50 | 71 | 10:36 | 47 | 67 |
| vs prior day: below low | 10:38 | 46 | 67 | 10:18 | 53 | 71 |
| Open between: R1-R2 | 10:32 | 50 | 68 | 10:12 | 56 | 77 |
| Open between: PP-R1 | 10:47 | 44 | 66 | 10:32 | 49 | 68 |
| Open between: S1-PP | 10:24 | 53 | 72 | 10:45 | 43 | 65 |
| Open between: S2-S1 | 10:29 | 50 | 68 | 10:17 | 53 | 72 |

**camarilla, NQ: when the furthest level above / below the open is first touched, by condition (median time; % by 10:30; % by 12:00)**

| condition | above the open: median | by 10:30 | by 12:00 | below the open: median | by 10:30 | by 12:00 |
|---|---|---|---|---|---|---|
| All days | 10:30 | 50 | 69 | 10:20 | 53 | 72 |
| Furthest level touched overnight: yes | 09:50 | 66 | 79 | 09:46 | 72 | 85 |
| Furthest level touched overnight: no | 11:08 | 38 | 62 | 11:05 | 37 | 62 |
| Overnight: up > 0.25 range | 10:03 | 61 | 78 | 10:58 | 42 | 63 |
| Overnight: up < 0.25 | 10:20 | 53 | 71 | 10:26 | 51 | 70 |
| Overnight: down < 0.25 | 10:37 | 46 | 68 | 10:12 | 55 | 75 |
| Overnight: down > 0.25 range | 11:29 | 35 | 57 | 09:49 | 70 | 85 |
| vs prior week: above high | 10:21 | 53 | 72 | 10:27 | 51 | 70 |
| vs prior week: upper half | 10:31 | 49 | 69 | 10:16 | 54 | 73 |
| vs prior week: lower half | 10:30 | 49 | 70 | 10:15 | 55 | 74 |
| vs prior week: below low | 10:34 | 49 | 65 | 10:25 | 52 | 71 |
| vs prior day: above high | 10:02 | 61 | 78 | 10:53 | 44 | 65 |
| vs prior day: upper half | 10:27 | 51 | 71 | 10:32 | 49 | 69 |
| vs prior day: lower half | 10:47 | 45 | 64 | 10:09 | 58 | 76 |
| vs prior day: below low | 11:08 | 40 | 59 | 09:44 | 71 | 85 |
| Open between: H4-H5 | 10:02 | 66 | 82 | 10:58 | 44 | 64 |
| Open between: H3-H4 | 10:06 | 59 | 78 | 10:56 | 42 | 63 |
| Open between: H2-H3 | 09:51 | 64 | 77 | 10:57 | 44 | 65 |
| Open between: H1-H2 | 10:07 | 56 | 74 | 10:34 | 49 | 69 |
| Open between: C-H1 | 10:44 | 44 | 66 | 10:16 | 56 | 74 |
| Open between: L1-C | 10:34 | 48 | 69 | 10:30 | 50 | 72 |
| Open between: L2-L1 | 10:32 | 49 | 67 | 10:16 | 54 | 75 |
| Open between: L3-L2 | 11:03 | 41 | 64 | 10:00 | 64 | 78 |
| Open between: L4-L3 | 11:29 | 32 | 57 | 09:55 | 66 | 82 |
| Open between: L5-L4 | 12:00 | 35 | 50 | 09:40 | 78 | 89 |

#### ES

**ES: share of furthest-level touches (and of the RTH high / low) in each half hour, %**

| | days | median | 09:30 | 10:00 | 10:30 | 11:00 | 11:30 | 12:00 | 12:30 | 13:00 | 13:30 | 14:00 | 14:30 | 15:00 | 15:30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| floor furthest level, either side | 4,292 | 10:43 | 33 | 12 | 8.7 | 5.6 | 5.4 | 4.3 | 4.0 | 4.0 | 3.3 | 4.2 | 3.8 | 4.7 | 7.0 |
| camarilla furthest level, either side | 5,946 | 10:41 | 33 | 13 | 8.4 | 5.8 | 5.2 | 4.1 | 3.6 | 3.5 | 3.1 | 4.6 | 3.7 | 4.6 | 7.3 |
| RTH high (for reference) | 3,585 | 12:06 | 25 | 9.3 | 5.9 | 5.7 | 3.4 | 3.3 | 2.8 | 3.1 | 3.7 | 3.7 | 5.2 | 6.8 | 23 |
| RTH low (for reference) | 3,585 | 11:08 | 29 | 11 | 7.8 | 5.3 | 4.6 | 3.5 | 3.0 | 3.5 | 3.4 | 4.5 | 4.1 | 5.4 | 14 |

**floor, ES: when the furthest level is first touched, by which level it was (either side of the open)**

| furthest level | days | median time | % by 10:00 | by 10:30 | by 11:00 | by 12:00 | by 14:00 |
|---|---|---|---|---|---|---|---|
| R3 | 134 | 12:21 | 16 | 25 | 32 | 45 | 67 |
| R2 | 381 | 11:56 | 20 | 31 | 40 | 51 | 70 |
| R1 | 1,001 | 10:33 | 37 | 49 | 57 | 68 | 83 |
| PP | 1,352 | 10:08 | 44 | 58 | 67 | 78 | 88 |
| S1 | 791 | 10:54 | 31 | 42 | 51 | 63 | 80 |
| S2 | 354 | 11:42 | 22 | 33 | 42 | 54 | 71 |
| S3 | 211 | 12:28 | 19 | 29 | 37 | 44 | 69 |

**camarilla, ES: when the furthest level is first touched, by which level it was (either side of the open)**

| furthest level | days | median time | % by 10:00 | by 10:30 | by 11:00 | by 12:00 | by 14:00 |
|---|---|---|---|---|---|---|---|
| H4 | 785 | 10:59 | 31 | 43 | 50 | 62 | 78 |
| H3 | 791 | 10:36 | 36 | 48 | 57 | 69 | 83 |
| H2 | 420 | 10:22 | 40 | 52 | 62 | 72 | 82 |
| H1 | 427 | 10:20 | 38 | 53 | 58 | 70 | 81 |
| C | 411 | 10:11 | 44 | 56 | 65 | 73 | 84 |
| L1 | 386 | 10:16 | 41 | 55 | 62 | 69 | 82 |
| L2 | 379 | 10:35 | 33 | 48 | 58 | 68 | 80 |
| L3 | 719 | 10:33 | 34 | 49 | 57 | 68 | 84 |
| L4 | 639 | 11:11 | 26 | 39 | 48 | 60 | 77 |

**floor, ES: when the furthest level above / below the open is first touched, by condition (median time; % by 10:30; % by 12:00)**

| condition | above the open: median | by 10:30 | by 12:00 | below the open: median | by 10:30 | by 12:00 |
|---|---|---|---|---|---|---|
| All days | 10:43 | 46 | 65 | 10:44 | 44 | 64 |
| Furthest level touched overnight: yes | 09:48 | 68 | 82 | 09:49 | 69 | 86 |
| Furthest level touched overnight: no | 11:47 | 30 | 53 | 12:07 | 26 | 49 |
| Overnight: up > 0.25 range | 10:20 | 53 | 70 | 10:38 | 47 | 67 |
| Overnight: up < 0.25 | 11:04 | 39 | 62 | 11:22 | 37 | 58 |
| Overnight: down < 0.25 | 11:00 | 42 | 60 | 10:44 | 43 | 63 |
| Overnight: down > 0.25 range | 10:39 | 48 | 67 | 10:30 | 50 | 69 |
| vs prior week: above high | 10:47 | 46 | 64 | 10:50 | 44 | 64 |
| vs prior week: upper half | 10:35 | 48 | 66 | 10:40 | 44 | 65 |
| vs prior week: lower half | 10:49 | 43 | 65 | 10:45 | 45 | 65 |
| vs prior week: below low | 10:53 | 44 | 63 | 10:36 | 46 | 67 |
| vs prior day: above high | 10:30 | 50 | 67 | 10:59 | 40 | 63 |
| vs prior day: upper half | 10:51 | 44 | 62 | 10:39 | 46 | 66 |
| vs prior day: lower half | 10:36 | 47 | 67 | 11:15 | 38 | 58 |
| vs prior day: below low | 11:04 | 40 | 63 | 10:14 | 55 | 72 |
| Open between: R1-R2 | 10:41 | 43 | 64 | 10:12 | 53 | 73 |
| Open between: PP-R1 | 10:55 | 43 | 61 | 10:43 | 45 | 65 |
| Open between: S1-PP | 10:28 | 50 | 69 | 11:13 | 37 | 59 |
| Open between: S2-S1 | 10:41 | 46 | 66 | 10:29 | 50 | 69 |

**camarilla, ES: when the furthest level above / below the open is first touched, by condition (median time; % by 10:30; % by 12:00)**

| condition | above the open: median | by 10:30 | by 12:00 | below the open: median | by 10:30 | by 12:00 |
|---|---|---|---|---|---|---|
| All days | 10:47 | 45 | 64 | 10:36 | 48 | 67 |
| Furthest level touched overnight: yes | 10:00 | 61 | 76 | 09:54 | 67 | 82 |
| Furthest level touched overnight: no | 11:44 | 30 | 53 | 11:45 | 29 | 53 |
| Overnight: up > 0.25 range | 10:10 | 58 | 76 | 11:05 | 38 | 59 |
| Overnight: up < 0.25 | 10:28 | 50 | 69 | 10:51 | 44 | 65 |
| Overnight: down < 0.25 | 11:14 | 38 | 58 | 10:23 | 52 | 71 |
| Overnight: down > 0.25 range | 11:54 | 31 | 51 | 10:04 | 61 | 79 |
| vs prior week: above high | 10:36 | 48 | 67 | 10:44 | 44 | 65 |
| vs prior week: upper half | 10:44 | 46 | 65 | 10:30 | 50 | 71 |
| vs prior week: lower half | 10:55 | 42 | 62 | 10:30 | 50 | 68 |
| vs prior week: below low | 11:17 | 42 | 60 | 10:22 | 52 | 68 |
| vs prior day: above high | 10:08 | 58 | 74 | 11:05 | 38 | 61 |
| vs prior day: upper half | 10:38 | 47 | 66 | 10:42 | 45 | 66 |
| vs prior day: lower half | 11:09 | 39 | 60 | 10:28 | 51 | 69 |
| vs prior day: below low | 11:44 | 33 | 52 | 09:56 | 69 | 83 |
| Open between: H4-H5 | 10:04 | 68 | 84 | 10:56 | 41 | 64 |
| Open between: H3-H4 | 10:21 | 52 | 72 | 11:22 | 35 | 58 |
| Open between: H2-H3 | 10:02 | 59 | 75 | 10:58 | 43 | 63 |
| Open between: H1-H2 | 10:25 | 51 | 71 | 10:59 | 42 | 64 |
| Open between: C-H1 | 10:43 | 46 | 66 | 10:36 | 48 | 66 |
| Open between: L1-C | 11:10 | 39 | 59 | 10:32 | 49 | 68 |
| Open between: L2-L1 | 10:56 | 42 | 59 | 10:25 | 53 | 71 |
| Open between: L3-L2 | 11:23 | 35 | 58 | 09:59 | 60 | 74 |
| Open between: L4-L3 | 12:01 | 28 | 49 | 10:11 | 57 | 80 |
| Open between: L5-L4 | 12:02 | 30 | 50 | 09:58 | 68 | 82 |

#### GC

09:30-16:00 is the middle of gold's day (its range starts forming in London), so its RTH levels are reached earlier
and its RTH high / low cluster less at the close than the indices'.

**GC: share of furthest-level touches (and of the RTH high / low) in each half hour, %**

| | days | median | 09:30 | 10:00 | 10:30 | 11:00 | 11:30 | 12:00 | 12:30 | 13:00 | 13:30 | 14:00 | 14:30 | 15:00 | 15:30 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| floor furthest level, either side | 3,064 | 10:13 | 40 | 17 | 10 | 6.4 | 4.5 | 3.8 | 2.8 | 3.2 | 2.3 | 3.6 | 3.0 | 2.2 | 1.6 |
| camarilla furthest level, either side | 4,382 | 10:17 | 39 | 16 | 9.3 | 7.2 | 4.8 | 3.3 | 3.5 | 3.5 | 2.7 | 3.8 | 2.4 | 2.5 | 2.1 |
| RTH high (for reference) | 2,977 | 10:45 | 33 | 12 | 8.0 | 7.1 | 5.0 | 3.9 | 3.6 | 4.5 | 3.4 | 3.9 | 3.6 | 4.0 | 7.7 |
| RTH low (for reference) | 2,977 | 10:41 | 32 | 14 | 8.7 | 6.5 | 4.6 | 4.1 | 3.8 | 3.8 | 3.7 | 4.3 | 3.2 | 4.2 | 7.0 |

**floor, GC: when the furthest level is first touched, by which level it was (either side of the open)**

| furthest level | days | median time | % by 10:00 | by 10:30 | by 11:00 | by 12:00 | by 14:00 |
|---|---|---|---|---|---|---|---|
| R3 | 156 | 11:00 | 31 | 46 | 50 | 59 | 83 |
| R2 | 255 | 10:27 | 36 | 51 | 62 | 74 | 87 |
| R1 | 602 | 10:06 | 43 | 60 | 70 | 80 | 90 |
| PP | 996 | 10:01 | 47 | 65 | 73 | 83 | 93 |
| S1 | 578 | 10:21 | 36 | 54 | 65 | 79 | 90 |
| S2 | 248 | 10:34 | 34 | 49 | 61 | 74 | 88 |
| S3 | 150 | 10:47 | 31 | 46 | 55 | 65 | 81 |

**camarilla, GC: when the furthest level is first touched, by which level it was (either side of the open)**

| furthest level | days | median time | % by 10:00 | by 10:30 | by 11:00 | by 12:00 | by 14:00 |
|---|---|---|---|---|---|---|---|
| H4 | 503 | 10:18 | 37 | 54 | 64 | 77 | 90 |
| H3 | 557 | 10:20 | 40 | 53 | 62 | 76 | 89 |
| H2 | 305 | 10:06 | 44 | 59 | 67 | 77 | 89 |
| H1 | 363 | 10:06 | 44 | 59 | 66 | 76 | 89 |
| C | 341 | 10:01 | 47 | 62 | 69 | 80 | 92 |
| L1 | 342 | 10:13 | 39 | 56 | 67 | 80 | 92 |
| L2 | 306 | 10:26 | 36 | 51 | 62 | 71 | 87 |
| L3 | 520 | 10:15 | 39 | 57 | 66 | 76 | 91 |
| L4 | 491 | 10:26 | 32 | 52 | 60 | 75 | 87 |

**floor, GC: when the furthest level above / below the open is first touched, by condition (median time; % by 10:30; % by 12:00)**

| condition | above the open: median | by 10:30 | by 12:00 | below the open: median | by 10:30 | by 12:00 |
|---|---|---|---|---|---|---|
| All days | 10:10 | 58 | 78 | 10:16 | 56 | 77 |
| Furthest level touched overnight: yes | 09:51 | 71 | 88 | 09:57 | 69 | 86 |
| Furthest level touched overnight: no | 11:06 | 37 | 62 | 10:57 | 37 | 65 |
| Overnight: up > 0.25 range | 10:01 | 64 | 82 | 10:10 | 59 | 79 |
| Overnight: up < 0.25 | 10:25 | 52 | 74 | 10:40 | 47 | 69 |
| Overnight: down < 0.25 | 10:23 | 53 | 72 | 10:15 | 56 | 78 |
| Overnight: down > 0.25 range | 10:06 | 59 | 81 | 10:14 | 57 | 80 |
| vs prior week: above high | 10:10 | 58 | 77 | 10:14 | 58 | 78 |
| vs prior week: upper half | 10:10 | 57 | 78 | 10:16 | 54 | 76 |
| vs prior week: lower half | 10:11 | 57 | 77 | 10:22 | 54 | 77 |
| vs prior week: below low | 10:15 | 58 | 79 | 10:20 | 54 | 73 |
| vs prior day: above high | 10:08 | 60 | 79 | 10:10 | 59 | 79 |
| vs prior day: upper half | 10:08 | 58 | 76 | 10:13 | 58 | 78 |
| vs prior day: lower half | 10:12 | 57 | 77 | 10:34 | 48 | 71 |
| vs prior day: below low | 10:12 | 58 | 81 | 10:14 | 57 | 81 |
| Open between: R1-R2 | 10:23 | 53 | 76 | 10:00 | 66 | 85 |
| Open between: PP-R1 | 10:18 | 55 | 75 | 10:13 | 58 | 76 |
| Open between: S1-PP | 10:06 | 59 | 78 | 10:34 | 47 | 74 |
| Open between: S2-S1 | 10:04 | 62 | 81 | 10:23 | 53 | 80 |
| Open between: S3-S2 | 10:08 | 61 | 83 | 10:15 | 59 | 75 |

**camarilla, GC: when the furthest level above / below the open is first touched, by condition (median time; % by 10:30; % by 12:00)**

| condition | above the open: median | by 10:30 | by 12:00 | below the open: median | by 10:30 | by 12:00 |
|---|---|---|---|---|---|---|
| All days | 10:14 | 55 | 77 | 10:19 | 55 | 76 |
| Furthest level touched overnight: yes | 10:00 | 64 | 82 | 10:02 | 63 | 81 |
| Furthest level touched overnight: no | 10:56 | 39 | 67 | 11:04 | 35 | 64 |
| Overnight: up > 0.25 range | 09:54 | 67 | 85 | 10:43 | 45 | 69 |
| Overnight: up < 0.25 | 10:06 | 59 | 80 | 10:27 | 51 | 72 |
| Overnight: down < 0.25 | 10:28 | 51 | 74 | 10:06 | 61 | 80 |
| Overnight: down > 0.25 range | 10:36 | 47 | 71 | 10:02 | 65 | 84 |
| vs prior week: above high | 10:11 | 55 | 75 | 10:23 | 53 | 74 |
| vs prior week: upper half | 10:10 | 58 | 78 | 10:20 | 53 | 74 |
| vs prior week: lower half | 10:19 | 54 | 76 | 10:21 | 55 | 76 |
| vs prior week: below low | 10:28 | 50 | 77 | 10:13 | 57 | 76 |
| vs prior day: above high | 09:58 | 65 | 85 | 10:30 | 50 | 71 |
| vs prior day: upper half | 10:08 | 59 | 78 | 10:25 | 52 | 73 |
| vs prior day: lower half | 10:23 | 52 | 75 | 10:18 | 54 | 76 |
| vs prior day: below low | 10:36 | 47 | 70 | 09:52 | 72 | 88 |
| Open between: H4-H5 | 09:52 | 70 | 88 | 10:34 | 48 | 70 |
| Open between: H3-H4 | 10:00 | 64 | 83 | 10:43 | 47 | 71 |
| Open between: H2-H3 | 09:50 | 69 | 86 | 10:56 | 41 | 69 |
| Open between: H1-H2 | 10:09 | 59 | 79 | 10:32 | 49 | 73 |
| Open between: C-H1 | 10:09 | 56 | 79 | 10:21 | 54 | 72 |
| Open between: L1-C | 10:22 | 53 | 74 | 10:23 | 51 | 72 |
| Open between: L2-L1 | 10:34 | 50 | 73 | 10:03 | 67 | 83 |
| Open between: L3-L2 | 10:35 | 48 | 73 | 09:52 | 71 | 87 |
| Open between: L4-L3 | 10:52 | 40 | 67 | 10:12 | 59 | 80 |
| Open between: L5-L4 | 10:32 | 48 | 72 | 09:50 | 72 | 90 |

### 1.11 Weekly levels: the furthest level reached in the week, and when

`weekly_timing.py`. Weekly floor / Camarilla levels from the prior week, over the whole futures week (Sunday 18:00 -
Friday 17:00, overnight included). On each side of the week's open (Sunday 18:00), the furthest level is the last
one the week touched before stopping short of the next one out; its time is its first touch. The week's high / low
is given for comparison.

- **by Mon close ... by Thu close**: share already reached by 17:00 on that day.
- **Time-of-day columns** (18-03 Asia, 03-08 London, 08-09:30, 09:30-12, 12-16, 16-17) pool all five days.
- **Weekday rows** are sessions: Mon = Sunday 18:00 - Monday 17:00.
- **Median times** are calendar day and clock, so "Tue 22:00" is in the Wednesday session.
- **Conditions** known at the week's open: the open vs the prior week's high / low (the week opens near Friday's
  close, so "above high" / "below low" are rare), the opening zone, and whether the prior week closed up or down.
  "Already touched on Monday" is an after-Monday split, the weekly counterpart of "touched overnight"; its
  "by Tue close" is 100% by construction.
- Rows with fewer than 20 weeks are left out or shown as "-".

2023+, every condition and per side: `results/weekly_furthest_time.csv`, `results/weekly_furthest.csv`,
`results/weekly_furthest_time_matrix.csv`, `results/weekly_timing_summary.txt`.

#### NQ

**NQ: first touch of the furthest weekly level, and the week's high / low for reference (%)**

| | weeks | median | by Mon close | by Tue close | by Wed close | by Thu close | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| floor furthest level, either side | 935 | Wed 09:34 | 24 | 44 | 63 | 82 | 19 | 10 | 5.5 | 34 | 26 | 5.2 |
| camarilla furthest level, either side | 1,363 | Tue 14:19 | 32 | 53 | 69 | 84 | 22 | 13 | 6.7 | 34 | 21 | 3.6 |
| week high | 727 | Thu 03:46 | 19 | 34 | 47 | 62 | 16 | 12 | 7.3 | 29 | 25 | 11 |
| week low | 727 | Tue 16:27 | 33 | 50 | 62 | 76 | 24 | 9.1 | 3.7 | 33 | 24 | 6.5 |

**NQ: furthest-level first touches by weekday and time of day, floor and Camarilla pooled (% of all)**

| | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 | day total |
|---|---|---|---|---|---|---|---|
| Mon | 10 | 2.8 | 1.0 | 8.7 | 4.4 | 0.8 | 28 |
| Tue | 3.3 | 2.9 | 1.2 | 7.8 | 4.6 | 0.8 | 21 |
| Wed | 2.4 | 2.0 | 0.9 | 6.2 | 5.0 | 1.2 | 18 |
| Thu | 3.1 | 1.8 | 1.0 | 5.5 | 4.4 | 1.2 | 17 |
| Fri | 2.0 | 1.5 | 1.9 | 5.9 | 5.1 | 0.4 | 17 |

**floor, NQ: by which level was the furthest (either side of the week's open)**

| furthest level | % of weeks | median time | by Mon close | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|---|
| R3 | 3.6 | Thu 15:07 | 0.0 | 3.9 | 19 | 58 |
| R2 | 13 | Thu 03:02 | 3.2 | 13 | 45 | 74 |
| R1 | 36 | Wed 09:47 | 13 | 41 | 62 | 83 |
| PP | 35 | Mon 15:38 | 52 | 74 | 85 | 93 |
| S1 | 23 | Wed 09:33 | 25 | 46 | 67 | 85 |
| S2 | 11 | Wed 16:24 | 14 | 31 | 51 | 73 |
| S3 | 6.2 | Thu 16:00 | 2.2 | 11 | 22 | 51 |

No level reached above the week's open: 34% of weeks; below: 38%.

**camarilla, NQ: by which level was the furthest (either side of the week's open)**

| furthest level | % of weeks | median time | by Mon close | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|---|
| H5 | 13 | Thu 01:42 | 2.2 | 13 | 41 | 69 |
| H4 | 30 | Wed 13:48 | 7.8 | 34 | 55 | 82 |
| H3 | 30 | Tue 11:59 | 32 | 54 | 73 | 82 |
| H2 | 11 | Tue 08:32 | 40 | 67 | 76 | 84 |
| H1 | 9.1 | Mon 09:33 | 74 | 89 | 92 | 97 |
| C | 10 | Sun 18:42 | 81 | 85 | 89 | 95 |
| L1 | 10 | Mon 09:43 | 64 | 79 | 92 | 97 |
| L2 | 11 | Mon 16:04 | 53 | 77 | 86 | 94 |
| L3 | 24 | Tue 07:42 | 39 | 66 | 78 | 87 |
| L4 | 24 | Wed 10:01 | 22 | 42 | 64 | 84 |
| L5 | 16 | Wed 16:19 | 10 | 27 | 51 | 74 |

No level reached above the week's open: 4.3% of weeks; below: 8.2%.

**floor, NQ: first touch of the furthest level above / below the week's open, by condition (median; % by Tue close)**

| condition | above: median | by Tue close | below: median | by Tue close |
|---|---|---|---|---|
| All weeks | Wed 10:17 | 40 | Wed 03:26 | 48 |
| Furthest level already touched on Monday: yes | Mon 09:30 | 100 | Mon 09:36 | 100 |
| Furthest level already touched on Monday: no | Wed 15:34 | 27 | Wed 16:18 | 27 |
| Open vs prior week: above high | - | - | - | - |
| Open vs prior week: upper half | Wed 15:39 | 28 | Tue 18:02 | 50 |
| Open vs prior week: lower half | Tue 15:24 | 53 | Wed 08:20 | 46 |
| Open vs prior week: below low | - | - | - | - |
| Prior week: up | Wed 11:49 | 36 | Wed 08:30 | 47 |
| Prior week: down | Wed 04:22 | 45 | Tue 16:00 | 51 |
| Open between: PP-R1 | Wed 14:09 | 31 | Wed 03:24 | 49 |
| Open between: S1-PP | Tue 16:32 | 50 | Wed 05:42 | 47 |

**camarilla, NQ: first touch of the furthest level above / below the week's open, by condition (median; % by Tue close)**

| condition | above: median | by Tue close | below: median | by Tue close |
|---|---|---|---|---|
| All weeks | Tue 22:00 | 48 | Tue 10:34 | 57 |
| Furthest level already touched on Monday: yes | Mon 09:30 | 100 | Mon 05:10 | 100 |
| Furthest level already touched on Monday: no | Wed 15:42 | 29 | Wed 12:19 | 32 |
| Open vs prior week: above high | Tue 09:36 | 57 | Wed 10:14 | 45 |
| Open vs prior week: upper half | Wed 04:53 | 46 | Tue 11:46 | 56 |
| Open vs prior week: lower half | Tue 15:17 | 52 | Tue 09:30 | 61 |
| Open vs prior week: below low | - | - | Mon 13:29 | 65 |
| Prior week: up | Tue 22:16 | 47 | Tue 11:48 | 55 |
| Prior week: down | Tue 18:26 | 50 | Tue 09:30 | 61 |
| Open between: H1-H2 | Tue 18:14 | 50 | Tue 12:02 | 59 |
| Open between: C-H1 | Tue 15:56 | 51 | Tue 10:54 | 56 |
| Open between: L1-C | Wed 03:50 | 46 | Tue 12:11 | 55 |
| Open between: L2-L1 | Tue 18:00 | 49 | Mon 12:24 | 74 |

#### ES

**ES: first touch of the furthest weekly level, and the week's high / low for reference (%)**

| | weeks | median | by Mon close | by Tue close | by Wed close | by Thu close | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| floor furthest level, either side | 841 | Wed 09:34 | 25 | 44 | 61 | 81 | 22 | 13 | 7.1 | 26 | 28 | 4.4 |
| camarilla furthest level, either side | 1,237 | Tue 15:50 | 32 | 51 | 67 | 84 | 24 | 14 | 8.0 | 28 | 24 | 2.7 |
| week high | 662 | Thu 07:31 | 19 | 32 | 44 | 61 | 17 | 13 | 7.1 | 25 | 28 | 11 |
| week low | 662 | Wed 04:08 | 33 | 49 | 60 | 76 | 26 | 11 | 3.6 | 27 | 27 | 5.6 |

**ES: furthest-level first touches by weekday and time of day, floor and Camarilla pooled (% of all)**

| | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 | day total |
|---|---|---|---|---|---|---|---|
| Mon | 12 | 3.4 | 1.4 | 6.4 | 5.2 | 0.5 | 29 |
| Tue | 2.9 | 3.2 | 1.2 | 6.5 | 4.1 | 1.0 | 19 |
| Wed | 2.6 | 1.6 | 1.4 | 5.1 | 5.4 | 0.7 | 17 |
| Thu | 3.4 | 2.5 | 1.7 | 4.5 | 5.6 | 0.8 | 19 |
| Fri | 2.2 | 2.5 | 1.9 | 4.5 | 5.5 | 0.6 | 17 |

**floor, ES: by which level was the furthest (either side of the week's open)**

| furthest level | % of weeks | median time | by Mon close | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|---|
| R3 | 3.0 | Thu 04:22 | 0.0 | 5.0 | 45 | 60 |
| R2 | 13 | Thu 12:04 | 1.1 | 13 | 31 | 59 |
| R1 | 36 | Wed 10:24 | 16 | 39 | 61 | 84 |
| PP | 32 | Mon 14:08 | 55 | 76 | 87 | 95 |
| S1 | 25 | Wed 09:31 | 25 | 44 | 66 | 87 |
| S2 | 10 | Thu 02:25 | 14 | 38 | 46 | 75 |
| S3 | 6.5 | Fri 06:29 | 0.0 | 4.7 | 14 | 42 |

No level reached above the week's open: 36% of weeks; below: 37%.

**camarilla, ES: by which level was the furthest (either side of the week's open)**

| furthest level | % of weeks | median time | by Mon close | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|---|
| H5 | 11 | Thu 10:35 | 1.3 | 12 | 36 | 59 |
| H4 | 31 | Wed 19:05 | 10 | 27 | 49 | 74 |
| H3 | 28 | Tue 09:56 | 34 | 59 | 74 | 89 |
| H2 | 11 | Tue 07:32 | 42 | 61 | 73 | 82 |
| H1 | 11 | Mon 09:22 | 66 | 74 | 81 | 89 |
| C | 10 | Sun 20:16 | 73 | 80 | 88 | 94 |
| L1 | 9.1 | Mon 03:42 | 73 | 90 | 95 | 98 |
| L2 | 12 | Mon 15:36 | 52 | 80 | 94 | 99 |
| L3 | 22 | Tue 11:56 | 34 | 58 | 72 | 88 |
| L4 | 23 | Wed 09:54 | 24 | 41 | 62 | 85 |
| L5 | 18 | Wed 22:58 | 13 | 34 | 48 | 78 |

No level reached above the week's open: 4.1% of weeks; below: 9.1%.

**floor, ES: first touch of the furthest level above / below the week's open, by condition (median; % by Tue close)**

| condition | above: median | by Tue close | below: median | by Tue close |
|---|---|---|---|---|
| All weeks | Wed 10:40 | 41 | Wed 05:11 | 47 |
| Furthest level already touched on Monday: yes | Mon 09:34 | 100 | Mon 06:06 | 100 |
| Furthest level already touched on Monday: no | Wed 19:46 | 24 | Wed 20:58 | 27 |
| Open vs prior week: above high | - | - | - | - |
| Open vs prior week: upper half | Wed 18:15 | 28 | Tue 22:00 | 49 |
| Open vs prior week: lower half | Tue 13:06 | 55 | Wed 12:05 | 42 |
| Open vs prior week: below low | - | - | - | - |
| Prior week: up | Wed 16:58 | 30 | Wed 05:11 | 48 |
| Prior week: down | Tue 14:40 | 52 | Wed 05:11 | 46 |
| Open between: PP-R1 | Wed 17:04 | 28 | Wed 03:32 | 48 |
| Open between: S1-PP | Tue 13:56 | 54 | Wed 11:03 | 44 |

**camarilla, ES: first touch of the furthest level above / below the week's open, by condition (median; % by Tue close)**

| condition | above: median | by Tue close | below: median | by Tue close |
|---|---|---|---|---|
| All weeks | Wed 07:58 | 46 | Tue 11:32 | 57 |
| Furthest level already touched on Monday: yes | Mon 08:14 | 100 | Mon 03:26 | 100 |
| Furthest level already touched on Monday: no | Wed 21:42 | 24 | Wed 14:35 | 32 |
| Open vs prior week: above high | Tue 09:39 | 56 | Wed 06:08 | 45 |
| Open vs prior week: upper half | Wed 08:53 | 45 | Tue 12:36 | 55 |
| Open vs prior week: lower half | Wed 03:37 | 46 | Tue 10:34 | 59 |
| Open vs prior week: below low | Tue 22:00 | 48 | Sun 22:48 | 82 |
| Prior week: up | Wed 10:01 | 43 | Tue 11:54 | 56 |
| Prior week: down | Tue 19:10 | 49 | Tue 10:48 | 57 |
| Open between: H1-H2 | Mon 19:56 | 77 | Tue 21:48 | 50 |
| Open between: C-H1 | Wed 06:00 | 46 | Tue 11:32 | 56 |
| Open between: L1-C | Wed 09:20 | 43 | Tue 12:20 | 55 |
| Open between: L2-L1 | Wed 11:52 | 38 | Mon 14:03 | 68 |

#### GC

**GC: first touch of the furthest weekly level, and the week's high / low for reference (%)**

| | weeks | median | by Mon close | by Tue close | by Wed close | by Thu close | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| floor furthest level, either side | 714 | Wed 01:34 | 27 | 47 | 65 | 83 | 33 | 16 | 17 | 22 | 12 | 1.0 |
| camarilla furthest level, either side | 1,050 | Tue 10:06 | 34 | 54 | 71 | 86 | 31 | 18 | 18 | 21 | 11 | 1.1 |
| week high | 564 | Wed 10:24 | 27 | 41 | 54 | 72 | 32 | 14 | 13 | 21 | 16 | 3.7 |
| week low | 564 | Wed 05:41 | 29 | 44 | 58 | 77 | 29 | 17 | 19 | 21 | 13 | 1.1 |

**GC: furthest-level first touches by weekday and time of day, floor and Camarilla pooled (% of all)**

| | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 | day total |
|---|---|---|---|---|---|---|---|
| Mon | 16 | 5.2 | 2.7 | 3.7 | 2.5 | 0.3 | 31 |
| Tue | 5.2 | 3.9 | 3.6 | 5.6 | 1.7 | 0.2 | 20 |
| Wed | 3.6 | 2.0 | 3.3 | 4.0 | 3.7 | 0.3 | 17 |
| Thu | 3.9 | 3.1 | 3.6 | 4.3 | 1.7 | 0.2 | 17 |
| Fri | 3.3 | 2.5 | 4.0 | 3.9 | 1.7 | 0.1 | 16 |

**floor, GC: by which level was the furthest (either side of the week's open)**

| furthest level | % of weeks | median time | by Mon close | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|---|
| R3 | 6.2 | Thu 10:11 | 2.9 | 8.6 | 29 | 57 |
| R2 | 13 | Thu 08:30 | 4.2 | 22 | 40 | 64 |
| R1 | 24 | Wed 06:01 | 18 | 42 | 66 | 82 |
| PP | 41 | Mon 08:59 | 57 | 75 | 87 | 95 |
| S1 | 25 | Wed 03:56 | 19 | 48 | 65 | 87 |
| S2 | 13 | Wed 23:14 | 4.1 | 21 | 47 | 78 |

No level reached above the week's open: 37% of weeks; below: 36%.

**camarilla, GC: by which level was the furthest (either side of the week's open)**

| furthest level | % of weeks | median time | by Mon close | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|---|
| H5 | 17 | Wed 20:12 | 7.4 | 21 | 48 | 72 |
| H4 | 22 | Wed 08:37 | 12 | 36 | 66 | 80 |
| H3 | 25 | Tue 09:53 | 31 | 55 | 68 | 84 |
| H2 | 10 | Mon 19:22 | 49 | 66 | 73 | 85 |
| H1 | 13 | Mon 06:07 | 67 | 89 | 93 | 96 |
| C | 12 | Sun 18:02 | 84 | 88 | 93 | 99 |
| L1 | 10 | Mon 04:47 | 66 | 86 | 95 | 98 |
| L2 | 11 | Mon 14:12 | 52 | 72 | 73 | 80 |
| L3 | 29 | Tue 08:27 | 38 | 62 | 80 | 93 |
| L4 | 22 | Wed 08:30 | 16 | 38 | 63 | 89 |
| L5 | 16 | Thu 02:44 | 13 | 29 | 46 | 77 |

No level reached above the week's open: 6.4% of weeks; below: 7.4%.

**floor, GC: first touch of the furthest level above / below the week's open, by condition (median; % by Tue close)**

| condition | above: median | by Tue close | below: median | by Tue close |
|---|---|---|---|---|
| All weeks | Wed 04:28 | 44 | Tue 20:10 | 49 |
| Furthest level already touched on Monday: yes | Mon 02:24 | 100 | Mon 02:22 | 100 |
| Furthest level already touched on Monday: no | Wed 18:07 | 25 | Wed 14:00 | 30 |
| Open vs prior week: above high | - | - | - | - |
| Open vs prior week: upper half | Wed 10:29 | 35 | Tue 09:38 | 58 |
| Open vs prior week: lower half | Tue 13:20 | 52 | Wed 11:05 | 37 |
| Open vs prior week: below low | - | - | - | - |
| Prior week: up | Wed 08:30 | 41 | Tue 10:12 | 54 |
| Prior week: down | Tue 21:36 | 48 | Wed 09:31 | 43 |
| Open between: PP-R1 | Wed 09:48 | 37 | Tue 09:46 | 57 |
| Open between: S1-PP | Tue 13:20 | 51 | Wed 11:05 | 37 |

**camarilla, GC: first touch of the furthest level above / below the week's open, by condition (median; % by Tue close)**

| condition | above: median | by Tue close | below: median | by Tue close |
|---|---|---|---|---|
| All weeks | Tue 10:25 | 54 | Tue 09:58 | 55 |
| Furthest level already touched on Monday: yes | Mon 00:38 | 100 | Mon 03:44 | 100 |
| Furthest level already touched on Monday: no | Wed 13:02 | 30 | Wed 12:34 | 31 |
| Open vs prior week: above high | - | - | - | - |
| Open vs prior week: upper half | Tue 10:12 | 55 | Tue 10:08 | 55 |
| Open vs prior week: lower half | Tue 13:02 | 51 | Tue 09:36 | 56 |
| Open vs prior week: below low | - | - | - | - |
| Prior week: up | Tue 10:12 | 55 | Tue 09:04 | 58 |
| Prior week: down | Tue 11:10 | 52 | Tue 11:02 | 52 |
| Open between: H1-H2 | Mon 10:08 | 81 | Wed 15:42 | 45 |
| Open between: C-H1 | Tue 22:21 | 48 | Tue 09:31 | 55 |
| Open between: L1-C | Tue 09:51 | 56 | Tue 10:00 | 55 |

### 1.12 Weekly touch rates by condition

`weekly_conditional.py`. The weekly counterpart of 1.7: there the day is split into the overnight (known at 09:30)
and RTH (what is counted); here the week is split into its **Monday session** (Sunday 18:00 - Monday 17:00, known at
the Tuesday session's open, Monday 18:00) and **Tuesday to Friday** (what is counted). Touched Tue-Fri = the high
from Monday 18:00 to Friday 17:00 is at or above the level and the low at or below it. Weeks without a Monday session
are left out: NQ 711, ES 652, GC 555 weeks.

- **Monday-session move**: Tuesday open minus the week's open, in units of the prior week's range; 0.10 of a week's
  range is roughly a third of a typical day's range.
- **Prior month** (condition 3, the counterpart of 1.7's prior week): the prior calendar month's high / low. Weeks
  with a contract roll between that month's start and the Tuesday open are left out, as the month would mix two
  contracts (NQ 381, ES 348, GC 294 weeks remain).
- **Prior week** (condition 5, the counterpart of 1.7's prior day): the week the levels come from.
- Cells with fewer than 20 weeks are "-". 2023+ and the rest-of-week close direction: `results/wcond_*.csv`,
  `results/wcond_summary.txt`.

**1. weekly floor: % touched Tue-Fri, if touched in the Monday session / if not (all years; - = fewer than 20 weeks)**

| level | NQ: Mon touched | Tue-Fri if Mon | if not | ES: Mon | if Mon | if not | GC: Mon | if Mon | if not |
|---|---|---|---|---|---|---|---|---|---|
| R3 | 0.0 | - | 3.4 | 0.0 | - | 2.9 | 0.2 | - | 6.7 |
| R2 | 0.8 | - | 16 | 0.5 | - | 16 | 1.6 | - | 18 |
| R1 | 10 | 75 | 47 | 11 | 74 | 45 | 11 | 78 | 36 |
| PP | 45 | 80 | 51 | 44 | 80 | 50 | 46 | 78 | 49 |
| S1 | 13 | 83 | 32 | 13 | 80 | 34 | 10 | 72 | 36 |
| S2 | 2.2 | - | 16 | 2.6 | - | 15 | 1.6 | - | 16 |
| S3 | 0.1 | - | 6.3 | 0.1 | - | 7.1 | 0.5 | - | 3.4 |

**1. weekly camarilla: % touched Tue-Fri, if touched in the Monday session / if not (all years; - = fewer than 20 weeks)**

| level | NQ: Mon touched | Tue-Fri if Mon | if not | ES: Mon | if Mon | if not | GC: Mon | if Mon | if not |
|---|---|---|---|---|---|---|---|---|---|
| H5 | 0.3 | - | 12 | 0.1 | - | 11 | 1.3 | - | 15 |
| H4 | 5.3 | 76 | 39 | 5.7 | 73 | 38 | 7.8 | 81 | 33 |
| H3 | 32 | 79 | 58 | 31 | 83 | 57 | 26 | 78 | 49 |
| H2 | 48 | 77 | 65 | 48 | 79 | 64 | 42 | 78 | 53 |
| H1 | 72 | 75 | 65 | 71 | 78 | 68 | 66 | 77 | 59 |
| C | 84 | 77 | 55 | 82 | 77 | 60 | 87 | 76 | 59 |
| L1 | 65 | 77 | 56 | 66 | 80 | 54 | 70 | 77 | 57 |
| L2 | 44 | 77 | 54 | 44 | 76 | 56 | 49 | 79 | 56 |
| L3 | 30 | 79 | 48 | 28 | 78 | 48 | 30 | 75 | 53 |
| L4 | 11 | 82 | 32 | 11 | 82 | 33 | 8.5 | 72 | 33 |
| L5 | 1.6 | - | 14 | 2.5 | - | 16 | 2.2 | - | 15 |

**2. Monday-session move, week open to Tuesday open, in prior-week ranges (floor, % touched Tue-Fri)**

| | Tuesday open | weeks | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|---|---|
| NQ | up > 0.10 range | 272 | 6.2 | 29 | 74 | 54 | 24 | 10 | 4.4 |
| NQ | up < 0.10 | 145 | 1.4 | 10 | 41 | 63 | 35 | 12 | 4.8 |
| NQ | down < 0.10 | 105 | 1.9 | 10 | 47 | 71 | 32 | 11 | 3.8 |
| NQ | down > 0.10 range | 189 | 1.6 | 6.3 | 25 | 72 | 66 | 34 | 12 |
| ES | up > 0.10 range | 253 | 4.7 | 26 | 68 | 55 | 26 | 11 | 5.5 |
| ES | up < 0.10 | 122 | 3.3 | 11 | 45 | 64 | 36 | 13 | 4.9 |
| ES | down < 0.10 | 99 | 2.0 | 11 | 35 | 67 | 34 | 11 | 5.1 |
| ES | down > 0.10 range | 178 | 0.6 | 7.3 | 30 | 73 | 65 | 31 | 12 |
| GC | up > 0.10 range | 180 | 17 | 38 | 66 | 59 | 16 | 6.7 | 1.1 |
| GC | up < 0.10 | 85 | 0.0 | 13 | 36 | 59 | 32 | 9.4 | 2.4 |
| GC | down < 0.10 | 100 | 3.0 | 12 | 35 | 66 | 41 | 16 | 1.0 |
| GC | down > 0.10 range | 190 | 2.1 | 7.9 | 23 | 66 | 64 | 28 | 8.9 |

**2. Monday-session move, week open to Tuesday open, in prior-week ranges (camarilla, % touched Tue-Fri)**

| | Tuesday open | weeks | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ | up > 0.10 range | 272 | 22 | 66 | 80 | 77 | 69 | 60 | 51 | 43 | 39 | 23 | 8.8 |
| NQ | up < 0.10 | 145 | 6.9 | 27 | 66 | 78 | 89 | 91 | 79 | 66 | 54 | 34 | 11 |
| NQ | down < 0.10 | 105 | 5.7 | 31 | 69 | 80 | 86 | 97 | 92 | 77 | 62 | 33 | 8.6 |
| NQ | down > 0.10 range | 189 | 5.3 | 22 | 40 | 52 | 57 | 67 | 76 | 85 | 85 | 62 | 31 |
| ES | up > 0.10 range | 253 | 19 | 64 | 82 | 80 | 72 | 58 | 50 | 43 | 36 | 23 | 10 |
| ES | up < 0.10 | 122 | 8.2 | 33 | 64 | 81 | 93 | 93 | 86 | 72 | 62 | 33 | 13 |
| ES | down < 0.10 | 99 | 8.1 | 19 | 60 | 71 | 82 | 91 | 88 | 82 | 61 | 34 | 10 |
| ES | down > 0.10 range | 178 | 3.4 | 24 | 45 | 52 | 65 | 75 | 80 | 81 | 80 | 67 | 33 |
| GC | up > 0.10 range | 180 | 33 | 63 | 79 | 81 | 75 | 61 | 51 | 44 | 34 | 16 | 6.7 |
| GC | up < 0.10 | 85 | 7.1 | 31 | 58 | 73 | 88 | 93 | 82 | 69 | 58 | 27 | 11 |
| GC | down < 0.10 | 100 | 9.0 | 28 | 53 | 64 | 78 | 91 | 89 | 82 | 68 | 34 | 14 |
| GC | down > 0.10 range | 190 | 7.4 | 18 | 37 | 43 | 55 | 67 | 74 | 80 | 80 | 61 | 28 |

**3. Tuesday open vs prior month's high / low (floor, % touched Tue-Fri)**

| | Tuesday open | weeks | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|---|---|
| NQ | above high | 116 | 3.5 | 24 | 59 | 55 | 29 | 7.8 | 6.0 |
| NQ | upper half | 165 | 1.2 | 12 | 44 | 67 | 39 | 19 | 12 |
| NQ | lower half | 61 | 1.6 | 11 | 46 | 62 | 51 | 26 | 3.3 |
| NQ | below low | 39 | 0.0 | 5.1 | 33 | 62 | 56 | 23 | 5.1 |
| ES | above high | 121 | 6.6 | 18 | 53 | 59 | 27 | 10 | 6.6 |
| ES | upper half | 146 | 2.7 | 12 | 42 | 70 | 47 | 21 | 10 |
| ES | lower half | 54 | 3.7 | 17 | 50 | 65 | 44 | 22 | 5.6 |
| ES | below low | 27 | 0.0 | 3.7 | 33 | 56 | 59 | 33 | 15 |
| GC | above high | 58 | 12 | 36 | 57 | 57 | 19 | 10 | 1.7 |
| GC | upper half | 83 | 7.2 | 19 | 40 | 66 | 41 | 17 | 6.0 |
| GC | lower half | 113 | 3.5 | 16 | 41 | 71 | 42 | 18 | 8.0 |
| GC | below low | 40 | 2.5 | 7.5 | 28 | 45 | 42 | 12 | 5.0 |

**3. Tuesday open vs prior month's high / low (camarilla, % touched Tue-Fri)**

| | Tuesday open | weeks | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ | above high | 116 | 13 | 43 | 68 | 72 | 75 | 75 | 66 | 56 | 52 | 34 | 8.6 |
| NQ | upper half | 165 | 8.5 | 34 | 59 | 70 | 72 | 73 | 70 | 61 | 56 | 39 | 20 |
| NQ | lower half | 61 | 13 | 41 | 57 | 67 | 66 | 64 | 61 | 67 | 62 | 38 | 23 |
| NQ | below low | 39 | 2.6 | 31 | 49 | 59 | 62 | 72 | 69 | 72 | 69 | 56 | 18 |
| ES | above high | 121 | 9.1 | 37 | 70 | 81 | 79 | 79 | 74 | 64 | 54 | 30 | 10 |
| ES | upper half | 146 | 10 | 36 | 58 | 66 | 77 | 79 | 77 | 71 | 62 | 45 | 24 |
| ES | lower half | 54 | 19 | 46 | 65 | 65 | 67 | 63 | 63 | 59 | 54 | 33 | 20 |
| ES | below low | 27 | 3.7 | 33 | 48 | 48 | 67 | 56 | 52 | 52 | 56 | 56 | 30 |
| GC | above high | 58 | 26 | 47 | 67 | 72 | 74 | 71 | 64 | 57 | 47 | 19 | 8.6 |
| GC | upper half | 83 | 18 | 36 | 58 | 61 | 69 | 69 | 64 | 65 | 58 | 41 | 16 |
| GC | lower half | 113 | 17 | 35 | 58 | 66 | 73 | 74 | 73 | 69 | 63 | 39 | 18 |
| GC | below low | 40 | 7.5 | 28 | 45 | 50 | 62 | 80 | 78 | 70 | 60 | 32 | 12 |

**4. Tuesday open between which weekly levels (zones with >= 3% of weeks) (floor, % touched Tue-Fri)**

| | Tuesday open | weeks | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|---|---|
| NQ | R1-R2 | 32 | 28 | 72 | 72 | 19 | 16 | 6.2 | 6.2 |
| NQ | PP-R1 | 429 | 2.3 | 18 | 58 | 61 | 28 | 9.3 | 4.4 |
| NQ | S1-PP | 201 | 2.0 | 6.0 | 36 | 81 | 55 | 24 | 7.5 |
| NQ | S2-S1 | 39 | 0.0 | 2.6 | 21 | 49 | 90 | 62 | 18 |
| ES | R1-R2 | 27 | 15 | 59 | 74 | 30 | 19 | 7.4 | 0.0 |
| ES | PP-R1 | 412 | 2.4 | 17 | 55 | 61 | 29 | 9.0 | 4.4 |
| ES | S1-PP | 169 | 1.8 | 8.9 | 37 | 80 | 57 | 25 | 9.5 |
| ES | S2-S1 | 30 | 0.0 | 3.3 | 17 | 47 | 97 | 57 | 30 |
| GC | R1-R2 | 29 | 41 | 76 | 86 | 31 | 0.0 | 0.0 | 0.0 |
| GC | PP-R1 | 234 | 6.4 | 23 | 56 | 68 | 23 | 6.4 | 1.3 |
| GC | S1-PP | 253 | 2.4 | 8.7 | 25 | 66 | 56 | 23 | 4.3 |
| GC | S2-S1 | 28 | 0.0 | 7.1 | 14 | 43 | 79 | 43 | 11 |

**4. Tuesday open between which weekly levels (zones with >= 3% of weeks) (camarilla, % touched Tue-Fri)**

| | Tuesday open | weeks | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ | H3-H4 | 102 | 24 | 79 | 83 | 68 | 55 | 46 | 37 | 32 | 30 | 17 | 5.9 |
| NQ | H2-H3 | 68 | 10 | 68 | 88 | 87 | 76 | 66 | 56 | 51 | 50 | 28 | 10 |
| NQ | H1-H2 | 106 | 18 | 46 | 81 | 93 | 92 | 79 | 68 | 56 | 44 | 31 | 12 |
| NQ | C-H1 | 122 | 4.9 | 25 | 67 | 78 | 93 | 96 | 83 | 70 | 54 | 28 | 9.0 |
| NQ | L1-C | 94 | 7.4 | 32 | 62 | 70 | 80 | 97 | 90 | 77 | 61 | 38 | 11 |
| NQ | L2-L1 | 54 | 5.6 | 20 | 48 | 70 | 80 | 87 | 100 | 91 | 78 | 50 | 15 |
| NQ | L3-L2 | 36 | 5.6 | 19 | 42 | 56 | 61 | 75 | 83 | 92 | 94 | 36 | 19 |
| NQ | L4-L3 | 76 | 5.3 | 26 | 42 | 54 | 55 | 62 | 71 | 87 | 97 | 72 | 28 |
| NQ | L5-L4 | 29 | 0.0 | 6.9 | 21 | 21 | 21 | 41 | 48 | 62 | 62 | 90 | 72 |
| ES | H3-H4 | 95 | 22 | 77 | 86 | 71 | 55 | 40 | 33 | 29 | 25 | 14 | 5.3 |
| ES | H2-H3 | 68 | 13 | 54 | 90 | 94 | 79 | 63 | 57 | 51 | 44 | 32 | 16 |
| ES | H1-H2 | 76 | 6.6 | 47 | 78 | 93 | 96 | 79 | 64 | 49 | 41 | 30 | 14 |
| ES | C-H1 | 120 | 11 | 38 | 66 | 82 | 93 | 94 | 87 | 76 | 62 | 30 | 12 |
| ES | L1-C | 92 | 5.4 | 21 | 57 | 66 | 84 | 96 | 92 | 79 | 61 | 41 | 12 |
| ES | L2-L1 | 61 | 8.2 | 26 | 57 | 66 | 79 | 84 | 95 | 90 | 74 | 33 | 16 |
| ES | L3-L2 | 38 | 2.6 | 18 | 50 | 63 | 74 | 87 | 92 | 97 | 89 | 53 | 21 |
| ES | L4-L3 | 56 | 1.8 | 23 | 32 | 38 | 48 | 61 | 64 | 71 | 84 | 88 | 39 |
| ES | L5-L4 | 24 | 4.2 | 21 | 42 | 46 | 58 | 67 | 71 | 79 | 83 | 100 | 58 |
| GC | H4-H5 | 24 | 83 | 92 | 54 | 46 | 38 | 29 | 21 | 21 | 21 | 4.2 | 0.0 |
| GC | H3-H4 | 43 | 33 | 79 | 88 | 74 | 67 | 49 | 40 | 35 | 30 | 12 | 7.0 |
| GC | H2-H3 | 50 | 22 | 56 | 96 | 94 | 76 | 56 | 52 | 48 | 40 | 18 | 12 |
| GC | H1-H2 | 77 | 17 | 44 | 74 | 94 | 97 | 84 | 69 | 57 | 43 | 22 | 7.8 |
| GC | C-H1 | 74 | 8.1 | 31 | 57 | 72 | 88 | 96 | 85 | 69 | 57 | 28 | 9.5 |
| GC | L1-C | 91 | 6.6 | 23 | 47 | 59 | 77 | 95 | 91 | 84 | 69 | 32 | 13 |
| GC | L2-L1 | 68 | 8.8 | 19 | 47 | 53 | 68 | 82 | 94 | 94 | 81 | 46 | 18 |
| GC | L3-L2 | 41 | 15 | 22 | 34 | 41 | 56 | 68 | 80 | 93 | 93 | 63 | 27 |
| GC | L4-L3 | 56 | 7.1 | 20 | 38 | 46 | 54 | 66 | 68 | 77 | 86 | 73 | 20 |
| GC | L5-L4 | 25 | 0.0 | 16 | 20 | 20 | 24 | 32 | 36 | 44 | 52 | 72 | 72 |

**5. Tuesday open vs prior week's high / low (floor, % touched Tue-Fri)**

| | Tuesday open | weeks | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|---|---|
| NQ | above high | 151 | 8.0 | 38 | 74 | 32 | 15 | 5.3 | 4.6 |
| NQ | upper half | 320 | 2.5 | 15 | 51 | 71 | 34 | 9.4 | 4.1 |
| NQ | lower half | 172 | 2.3 | 5.2 | 40 | 84 | 52 | 26 | 8.1 |
| NQ | below low | 68 | 0.0 | 1.5 | 22 | 49 | 82 | 54 | 16 |
| ES | above high | 120 | 5.0 | 38 | 69 | 28 | 12 | 3.3 | 1.7 |
| ES | upper half | 321 | 3.1 | 13 | 49 | 71 | 36 | 12 | 5.6 |
| ES | lower half | 158 | 1.9 | 9.5 | 41 | 82 | 54 | 23 | 8.9 |
| ES | below low | 53 | 0.0 | 1.9 | 21 | 45 | 81 | 60 | 25 |
| GC | above high | 86 | 22 | 56 | 79 | 36 | 10 | 3.5 | 1.2 |
| GC | upper half | 189 | 6.9 | 18 | 48 | 77 | 27 | 7.9 | 2.1 |
| GC | lower half | 222 | 2.7 | 10 | 28 | 69 | 53 | 22 | 2.7 |
| GC | below low | 58 | 0.0 | 3.5 | 10 | 29 | 71 | 41 | 19 |

**5. Tuesday open vs prior week's high / low (camarilla, % touched Tue-Fri)**

| | Tuesday open | weeks | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ | above high | 151 | 19 | 52 | 76 | 74 | 71 | 62 | 50 | 38 | 32 | 19 | 6.6 |
| NQ | upper half | 320 | 12 | 40 | 64 | 71 | 76 | 78 | 74 | 68 | 58 | 36 | 10 |
| NQ | lower half | 172 | 8.1 | 42 | 66 | 77 | 76 | 78 | 77 | 74 | 69 | 44 | 23 |
| NQ | below low | 68 | 7.3 | 21 | 40 | 47 | 50 | 66 | 71 | 79 | 81 | 68 | 38 |
| ES | above high | 120 | 14 | 52 | 77 | 80 | 70 | 57 | 42 | 36 | 28 | 14 | 5.0 |
| ES | upper half | 321 | 9.0 | 38 | 64 | 72 | 80 | 81 | 79 | 71 | 60 | 38 | 14 |
| ES | lower half | 158 | 15 | 43 | 67 | 72 | 77 | 77 | 75 | 72 | 65 | 44 | 22 |
| ES | below low | 53 | 3.8 | 21 | 40 | 45 | 55 | 64 | 70 | 74 | 79 | 83 | 51 |
| GC | above high | 86 | 38 | 71 | 79 | 78 | 72 | 57 | 45 | 38 | 30 | 12 | 7.0 |
| GC | upper half | 189 | 16 | 37 | 66 | 71 | 75 | 78 | 75 | 69 | 60 | 31 | 10 |
| GC | lower half | 222 | 10 | 30 | 49 | 59 | 73 | 82 | 80 | 76 | 68 | 45 | 20 |
| GC | below low | 58 | 5.2 | 10 | 26 | 34 | 47 | 50 | 57 | 67 | 71 | 55 | 36 |

### 1.13 Weekly levels, Tuesday to Friday: furthest level and after the first touch, by condition

`weekly_paths.py`. The weekly counterpart of 1.8 and 1.9, with the same split and conditions as 1.12: the Monday
session (Sunday 18:00 - Monday 17:00) is known at the Tuesday open (Monday 18:00), and Tuesday to Friday 17:00 is
what is counted.

- **Furthest level**: on each side of the Tuesday open, the last level touched Tue-Fri before stopping short of the
  next one out. "None above / below" = no level on that side reached (or none there).
- **After the first Tue-Fri touch**: definitions as in 1.9, to Friday 17:00. Moves are in prior-week ranges, and the
  close is Friday's 17:00 close.
- The outermost levels (R3 in practice, as R4 = R3 + range is almost never reached; Camarilla H5 / L5, which have no
  next level) are "the furthest" whenever touched.
- **"Touched on"** = the session of the first Tue-Fri touch, an extra split for the after-touch part, like 1.9's time
  of touch.
- Rows or cells with fewer than 20 weeks / touches are "-".

2023+ and every split per measure: `results/weekly_tf_furthest.csv`, `results/weekly_tf_after.csv`,
`results/weekly_tf_summary.txt`.

#### NQ


**floor, NQ: % of weeks each level was the furthest reached Tue-Fri (- = fewer than 20 weeks)**

| Tuesday open | % of weeks | none above | R3 | R2 | R1 | PP | S1 | S2 | S3 | none below |
|---|---|---|---|---|---|---|---|---|---|---|
| All weeks | 100 | 33 | 3.4 | 13 | 36 | 34 | 23 | 10 | 5.9 | 40 |
| Monday: up > 0.10 range | 38 | 23 | 6.2 | 22 | 51 | 29 | 15 | 5.1 | 4.4 | 44 |
| Monday: up < 0.10 | 20 | 48 | 1.4 | 8.3 | 31 | 31 | 23 | 6.9 | 4.8 | 45 |
| Monday: down < 0.10 | 15 | 41 | 1.9 | 7.6 | 37 | 38 | 21 | 7.6 | 3.8 | 42 |
| Monday: down > 0.10 range | 27 | 32 | 1.6 | 4.8 | 19 | 42 | 37 | 21 | 10 | 31 |
| vs prior month: above high | 30 | 38 | 3.5 | 22 | 39 | 28 | 22 | 1.7 | 5.2 | 41 |
| vs prior month: upper half | 43 | 42 | 1.2 | 10 | 32 | 32 | 22 | 8.5 | 11 | 40 |
| vs prior month: lower half | 16 | 26 | 1.6 | 10 | 36 | 36 | 33 | 21 | 3.3 | 33 |
| vs prior month: below low | 10 | 31 | 0.0 | 5.1 | 31 | 38 | 33 | 15 | 5.1 | 41 |
| vs prior week: above high | 21 | 28 | 8.0 | 28 | 48 | 17 | 9.3 | 0.7 | 4.6 | 56 |
| vs prior week: upper half | 45 | 45 | 2.5 | 13 | 36 | 37 | 24 | 5.3 | 4.1 | 33 |
| vs prior week: lower half | 24 | 19 | 2.3 | 2.9 | 34 | 47 | 27 | 18 | 8.1 | 42 |
| vs prior week: below low | 10 | 24 | 0.0 | 1.5 | 21 | 26 | 41 | 34 | 12 | 37 |
| Open between: R1-R2 | 4.5 | 28 | 28 | 44 | 53 | 3.1 | 9.4 | 0.0 | 6.2 | 28 |
| Open between: PP-R1 | 60 | 42 | 2.3 | 16 | 40 | 33 | 19 | 4.9 | 4.4 | 39 |
| Open between: S1-PP | 28 | 19 | 2.0 | 4.0 | 30 | 45 | 31 | 16 | 7.5 | 45 |
| Open between: S2-S1 | 5.5 | 10 | 0.0 | 2.6 | 18 | 28 | 41 | 44 | 13 | 38 |

**floor, NQ: % of weeks the level was the furthest Tue-Fri / % of its Tue-Fri touches where it was, by its own Monday touch**

| | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|
| all weeks | 3.4 / 100 | 13 / 78 | 36 / 73 | 34 / 54 | 23 / 60 | 10 / 60 | 5.9 / 93 |
| touched Monday | - | - | 49 / 65 | 41 / 51 | 45 / 54 | - | - |
| not touched Monday | 3.4 / 100 | 13 / 81 | 35 / 74 | 29 / 58 | 20 / 63 | 10 / 63 | 5.9 / 93 |

**camarilla, NQ: % of weeks each level was the furthest reached Tue-Fri (- = fewer than 20 weeks)**

| Tuesday open | % of weeks | none above | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 | none below |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| All weeks | 100 | 9.1 | 12 | 30 | 26 | 12 | 9.1 | 11 | 10 | 11 | 20 | 23 | 15 | 13 |
| Monday: up > 0.10 range | 38 | 16 | 22 | 46 | 20 | 11 | 10 | 9.2 | 7.3 | 4.8 | 16 | 14 | 8.8 | 14 |
| Monday: up < 0.10 | 20 | 7.6 | 6.9 | 20 | 39 | 12 | 15 | 15 | 12 | 12 | 19 | 23 | 11 | 4.8 |
| Monday: down < 0.10 | 15 | 2.9 | 5.7 | 26 | 37 | 11 | 5.7 | 11 | 14 | 15 | 29 | 25 | 8.6 | 8.6 |
| Monday: down > 0.10 range | 27 | 4.2 | 5.3 | 16 | 19 | 12 | 4.8 | 11 | 10 | 15 | 21 | 33 | 31 | 20 |
| vs prior month: above high | 30 | 14 | 13 | 31 | 28 | 13 | 8.6 | 10 | 11 | 4.3 | 19 | 26 | 8.6 | 13 |
| vs prior month: upper half | 43 | 13 | 8.5 | 25 | 24 | 16 | 10 | 10 | 13 | 9.1 | 19 | 21 | 20 | 11 |
| vs prior month: lower half | 16 | 8.2 | 13 | 30 | 16 | 15 | 11 | 10 | 6.6 | 16 | 25 | 15 | 23 | 11 |
| vs prior month: below low | 10 | 5.1 | 2.6 | 28 | 21 | 15 | 7.7 | 26 | 5.1 | 7.7 | 15 | 33 | 18 | 15 |
| vs prior week: above high | 21 | 16 | 19 | 34 | 28 | 11 | 11 | 12 | 13 | 5.3 | 14 | 12 | 6.6 | 17 |
| vs prior week: upper half | 45 | 8.1 | 12 | 28 | 28 | 12 | 11 | 11 | 10 | 12 | 20 | 26 | 10 | 10 |
| vs prior week: lower half | 24 | 6.4 | 8.1 | 34 | 24 | 12 | 5.8 | 8.7 | 9.3 | 12 | 26 | 22 | 23 | 8.7 |
| vs prior week: below low | 10 | 5.9 | 7.3 | 13 | 19 | 7.3 | 2.9 | 16 | 4.4 | 10 | 13 | 34 | 37 | 29 |
| Open between: H3-H4 | 14 | 21 | 24 | 56 | 16 | 13 | 8.8 | 8.8 | 4.9 | 2.0 | 14 | 11 | 5.9 | 17 |
| Open between: H2-H3 | 10 | 12 | 10 | 57 | 21 | 10 | 10 | 10 | 4.4 | 1.5 | 22 | 18 | 10 | 13 |
| Open between: H1-H2 | 15 | 6.6 | 18 | 28 | 35 | 12 | 12 | 11 | 12 | 11 | 13 | 19 | 12 | 8.5 |
| Open between: C-H1 | 17 | 7.4 | 4.9 | 20 | 43 | 11 | 15 | 13 | 13 | 16 | 26 | 19 | 9.0 | 4.1 |
| Open between: L1-C | 13 | 4.3 | 7.4 | 24 | 30 | 8.5 | 10 | 16 | 14 | 16 | 22 | 28 | 11 | 10 |
| Open between: L2-L1 | 7.6 | 0.0 | 5.6 | 15 | 28 | 22 | 9.3 | 7.4 | 13 | 13 | 28 | 35 | 15 | 9.3 |
| Open between: L3-L2 | 5.1 | 8.3 | 5.6 | 14 | 22 | 14 | 5.6 | 14 | 8.3 | 8.3 | 58 | 17 | 19 | 5.6 |
| Open between: L4-L3 | 11 | 2.6 | 5.3 | 21 | 16 | 12 | 1.3 | 6.6 | 9.2 | 16 | 11 | 45 | 28 | 28 |
| Open between: L5-L4 | 4.1 | 10 | 0.0 | 6.9 | 14 | 0.0 | 0.0 | 21 | 6.9 | 14 | 0.0 | 28 | 72 | 28 |

**camarilla, NQ: % of weeks the level was the furthest Tue-Fri / % of its Tue-Fri touches where it was, by its own Monday touch**

| | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all weeks | 12 / 100 | 30 / 72 | 26 / 40 | 12 / 16 | 9.1 / 13 | 11 / 15 | 10 / 14 | 11 / 16 | 20 / 34 | 23 / 61 | 15 / 99 |
| touched Monday | - | 37 / 48 | 19 / 24 | 11 / 14 | 10 / 13 | 11 / 15 | 10 / 13 | 12 / 16 | 16 / 20 | 39 / 48 | - |
| not touched Monday | 12 / 100 | 29 / 75 | 29 / 50 | 12 / 19 | 7.5 / 12 | 10 / 19 | 10 / 18 | 9.1 / 17 | 21 / 44 | 21 / 65 | 14 / 100 |

**floor, NQ: after the first Tue-Fri touch, to Friday 17:00 (moves in prior-week ranges)**

| level | touches | reached next out | reached next back | next out first | next back first | neither | Friday close beyond | move through: median / p75 | move back: median / p75 | was the furthest |
|---|---|---|---|---|---|---|---|---|---|---|
| R3 | 24 | 0.0 | 4.2 | 0.0 | 4.2 | 96 | 54 | 0.18 / 0.39 | 0.11 / 0.20 | 100 |
| R2 | 116 | 22 | 23 | 21 | 23 | 56 | 69 | 0.27 / 0.52 | 0.17 / 0.36 | 78 |
| R1 | 356 | 27 | 28 | 27 | 26 | 47 | 58 | 0.25 / 0.48 | 0.25 / 0.54 | 73 |
| PP | 451 | 46 | 27 | 43 | 24 | 33 | 53 | 0.39 / 0.70 | 0.32 / 0.59 | 54 |
| S1 | 276 | 40 | 47 | 34 | 41 | 25 | 50 | 0.33 / 0.78 | 0.42 / 0.69 | 60 |
| S2 | 120 | 40 | 42 | 36 | 35 | 29 | 42 | 0.40 / 0.66 | 0.40 / 0.80 | 60 |
| S3 | 45 | 6.7 | 49 | 4.4 | 49 | 47 | 42 | 0.39 / 0.69 | 0.39 / 0.93 | 93 |

**floor, NQ: % of first Tue-Fri touches where the next level out came before the next level back, by condition (- = fewer than 20 touches)**

| condition | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|
| All touches | 0.0 | 21 | 27 | 43 | 34 | 36 | 4.4 |
| Level touched Monday: yes | - | - | 33 | 45 | 36 | - | - |
| Level touched Monday: no | 0.0 | 19 | 26 | 42 | 33 | 34 | 4.4 |
| Touched on: Tue | - | - | 39 | 46 | 40 | 41 | - |
| Touched on: Wed | - | 24 | 27 | 51 | 28 | 34 | - |
| Touched on: Thu | - | 16 | 7.4 | 34 | 34 | 25 | - |
| Touched on: Fri | - | 4.0 | 8.0 | 19 | 21 | 40 | 0.0 |
| Monday: up > 0.10 range | - | 21 | 30 | 43 | 36 | 38 | - |
| Monday: up < 0.10 | - | - | 24 | 51 | 33 | - | - |
| Monday: down < 0.10 | - | - | 20 | 44 | 29 | - | - |
| Monday: down > 0.10 range | - | - | 25 | 39 | 34 | 35 | 9.1 |
| vs prior month: above high | - | 11 | 33 | 47 | 18 | - | - |
| vs prior month: upper half | - | - | 27 | 50 | 42 | 50 | - |
| vs prior month: lower half | - | - | 21 | 37 | 23 | - | - |
| vs prior month: below low | - | - | - | 38 | 27 | - | - |
| vs prior week: above high | - | 21 | 35 | 46 | 27 | - | - |
| vs prior week: upper half | - | 16 | 28 | 45 | 24 | 40 | - |
| vs prior week: lower half | - | - | 13 | 41 | 43 | 27 | - |
| vs prior week: below low | - | - | - | 42 | 39 | 35 | - |

**camarilla, NQ: after the first Tue-Fri touch, to Friday 17:00 (moves in prior-week ranges)**

| level | touches | reached next out | reached next back | next out first | next back first | neither | Friday close beyond | move through: median / p75 | move back: median / p75 | was the furthest |
|---|---|---|---|---|---|---|---|---|---|---|
| H5 | 87 | 0.0 | 20 | - | - | - | 70 | 0.22 / 0.41 | 0.17 / 0.42 | 100 |
| H4 | 293 | 28 | 43 | 24 | 41 | 35 | 59 | 0.26 / 0.49 | 0.23 / 0.57 | 72 |
| H3 | 461 | 60 | 72 | 36 | 58 | 6.1 | 54 | 0.32 / 0.56 | 0.28 / 0.57 | 40 |
| H2 | 504 | 84 | 79 | 52 | 47 | 1.0 | 54 | 0.31 / 0.61 | 0.30 / 0.57 | 16 |
| H1 | 514 | 87 | 81 | 53 | 47 | 0.2 | 54 | 0.32 / 0.63 | 0.33 / 0.60 | 13 |
| C | 521 | 85 | 80 | 54 | 45 | 1.1 | 53 | 0.36 / 0.66 | 0.32 / 0.60 | 15 |
| L1 | 493 | 86 | 84 | 54 | 45 | 0.8 | 50 | 0.37 / 0.67 | 0.34 / 0.62 | 14 |
| L2 | 455 | 84 | 85 | 51 | 49 | 0.2 | 50 | 0.38 / 0.70 | 0.34 / 0.65 | 16 |
| L3 | 408 | 66 | 80 | 36 | 62 | 1.2 | 51 | 0.36 / 0.68 | 0.38 / 0.64 | 34 |
| L4 | 265 | 39 | 62 | 30 | 54 | 16 | 46 | 0.35 / 0.70 | 0.39 / 0.74 | 61 |
| L5 | 108 | 50 | 46 | - | - | - | 49 | 0.40 / 0.81 | 0.40 / 0.78 | 99 |

**camarilla, NQ: % of first Tue-Fri touches where the next level out came before the next level back, by condition (- = fewer than 20 touches)**

| condition | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All touches | - | 24 | 36 | 52 | 53 | 54 | 54 | 51 | 36 | 30 | - |
| Level touched Monday: yes | - | 48 | 54 | 48 | 52 | 54 | 55 | 47 | 49 | 33 | - |
| Level touched Monday: no | - | 22 | 25 | 56 | 54 | 52 | 53 | 55 | 27 | 29 | - |
| Touched on: Tue | - | 30 | 42 | 51 | 49 | 57 | 55 | 51 | 38 | 36 | - |
| Touched on: Wed | - | 39 | 32 | 57 | 69 | 47 | 49 | 49 | 40 | 27 | - |
| Touched on: Thu | - | 12 | 33 | 54 | 54 | 56 | 57 | 51 | 33 | 30 | - |
| Touched on: Fri | - | 2.4 | 11 | 46 | 50 | 40 | 43 | 56 | 18 | 16 | - |
| Monday: up > 0.10 range | - | 28 | 50 | 50 | 51 | 55 | 51 | 48 | 27 | 29 | - |
| Monday: up < 0.10 | - | 23 | 21 | 51 | 46 | 55 | 57 | 56 | 33 | 32 | - |
| Monday: down < 0.10 | - | 9.1 | 25 | 50 | 52 | 52 | 55 | 52 | 18 | 23 | - |
| Monday: down > 0.10 range | - | 22 | 26 | 57 | 64 | 54 | 54 | 49 | 51 | 31 | - |
| vs prior month: above high | - | 22 | 35 | 48 | 47 | 49 | 49 | 54 | 27 | 21 | - |
| vs prior month: upper half | - | 23 | 34 | 48 | 55 | 57 | 51 | 55 | 24 | 40 | - |
| vs prior month: lower half | - | 28 | 49 | 51 | 52 | 54 | 49 | 37 | 39 | 30 | - |
| vs prior month: below low | - | - | - | 52 | 50 | 25 | 67 | 57 | 52 | 27 | - |
| vs prior week: above high | - | 32 | 46 | 45 | 45 | 53 | 50 | 46 | 29 | 32 | - |
| vs prior week: upper half | - | 23 | 33 | 54 | 52 | 54 | 49 | 53 | 30 | 23 | - |
| vs prior week: lower half | - | 19 | 35 | 53 | 56 | 59 | 66 | 48 | 36 | 32 | - |
| vs prior week: below low | - | - | 22 | 59 | 62 | 40 | 54 | 52 | 64 | 41 | - |

#### ES


**floor, ES: % of weeks each level was the furthest reached Tue-Fri (- = fewer than 20 weeks)**

| Tuesday open | % of weeks | none above | R3 | R2 | R1 | PP | S1 | S2 | S3 | none below |
|---|---|---|---|---|---|---|---|---|---|---|
| All weeks | 100 | 36 | 2.9 | 13 | 34 | 33 | 25 | 8.7 | 6.6 | 40 |
| Monday: up > 0.10 range | 39 | 28 | 4.7 | 22 | 46 | 27 | 15 | 5.1 | 5.1 | 46 |
| Monday: up < 0.10 | 19 | 48 | 3.3 | 8.2 | 34 | 34 | 23 | 8.2 | 4.9 | 38 |
| Monday: down < 0.10 | 15 | 48 | 2.0 | 9.1 | 24 | 40 | 25 | 6.1 | 4.0 | 39 |
| Monday: down > 0.10 range | 27 | 32 | 0.6 | 6.7 | 22 | 38 | 38 | 16 | 11 | 33 |
| vs prior month: above high | 35 | 38 | 6.6 | 12 | 36 | 38 | 18 | 3.3 | 6.6 | 40 |
| vs prior month: upper half | 42 | 45 | 2.7 | 10 | 29 | 35 | 25 | 10 | 10 | 32 |
| vs prior month: lower half | 16 | 30 | 3.7 | 13 | 33 | 30 | 22 | 19 | 5.6 | 43 |
| vs prior month: below low | 7.8 | 26 | 0.0 | 3.7 | 30 | 33 | 44 | 7.4 | 15 | 41 |
| vs prior week: above high | 18 | 30 | 5.0 | 34 | 42 | 15 | 9.2 | 1.7 | 1.7 | 62 |
| vs prior week: upper half | 49 | 48 | 3.1 | 10 | 35 | 37 | 25 | 5.9 | 5.3 | 31 |
| vs prior week: lower half | 24 | 22 | 1.9 | 7.6 | 32 | 44 | 30 | 14 | 8.2 | 40 |
| vs prior week: below low | 8.1 | 13 | 0.0 | 1.9 | 19 | 25 | 42 | 26 | 21 | 47 |
| Open between: R1-R2 | 4.1 | 41 | 15 | 44 | 44 | 11 | 11 | 7.4 | 0.0 | 26 |
| Open between: PP-R1 | 63 | 45 | 2.4 | 15 | 38 | 32 | 20 | 4.6 | 4.1 | 39 |
| Open between: S1-PP | 26 | 21 | 1.8 | 7.1 | 28 | 43 | 32 | 16 | 8.9 | 43 |
| Open between: S2-S1 | 4.6 | 3.3 | 0.0 | 3.3 | 13 | 30 | 50 | 27 | 23 | 43 |

**floor, ES: % of weeks the level was the furthest Tue-Fri / % of its Tue-Fri touches where it was, by its own Monday touch**

| | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|
| all weeks | 2.9 / 100 | 13 / 84 | 34 / 70 | 33 / 53 | 25 / 62 | 8.7 / 52 | 6.6 / 91 |
| touched Monday | - | - | 39 / 53 | 43 / 54 | 43 / 55 | - | - |
| not touched Monday | 2.9 / 100 | 13 / 84 | 33 / 74 | 26 / 52 | 22 / 64 | 8.7 / 58 | 6.5 / 91 |

**camarilla, ES: % of weeks each level was the furthest reached Tue-Fri (- = fewer than 20 weeks)**

| Tuesday open | % of weeks | none above | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 | none below |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| All weeks | 100 | 10 | 11 | 30 | 26 | 12 | 14 | 9.2 | 8.6 | 10 | 21 | 21 | 16 | 11 |
| Monday: up > 0.10 range | 39 | 15 | 19 | 46 | 22 | 14 | 15 | 8.3 | 7.1 | 6.7 | 13 | 13 | 10 | 11 |
| Monday: up < 0.10 | 19 | 5.7 | 8.2 | 25 | 31 | 17 | 14 | 8.2 | 15 | 10 | 30 | 20 | 13 | 4.1 |
| Monday: down < 0.10 | 15 | 7.1 | 8.1 | 11 | 40 | 11 | 12 | 11 | 8.1 | 20 | 26 | 25 | 10 | 9.1 |
| Monday: down > 0.10 range | 27 | 7.9 | 3.4 | 21 | 21 | 7.3 | 13 | 10 | 6.7 | 10 | 22 | 31 | 31 | 17 |
| vs prior month: above high | 35 | 10 | 9.1 | 29 | 34 | 16 | 8.3 | 9.1 | 12 | 10 | 24 | 19 | 10 | 11 |
| vs prior month: upper half | 42 | 13 | 10 | 25 | 25 | 11 | 14 | 8.2 | 7.5 | 12 | 21 | 21 | 23 | 10 |
| vs prior month: lower half | 16 | 9.3 | 19 | 28 | 24 | 11 | 19 | 5.6 | 5.6 | 7.4 | 26 | 13 | 20 | 13 |
| vs prior month: below low | 7.8 | 11 | 3.7 | 30 | 15 | 0.0 | 33 | 11 | 7.4 | 7.4 | 15 | 22 | 22 | 22 |
| vs prior week: above high | 18 | 16 | 14 | 41 | 28 | 18 | 15 | 14 | 6.7 | 7.5 | 14 | 9.2 | 5.0 | 12 |
| vs prior week: upper half | 49 | 8.1 | 9.0 | 28 | 28 | 13 | 15 | 7.8 | 11 | 12 | 22 | 25 | 14 | 7.2 |
| vs prior week: lower half | 24 | 12 | 15 | 28 | 25 | 8.9 | 11 | 8.2 | 5.7 | 7.6 | 24 | 21 | 22 | 13 |
| vs prior week: below low | 8.1 | 5.7 | 3.8 | 17 | 19 | 5.7 | 9.4 | 9.4 | 9.4 | 11 | 13 | 26 | 43 | 26 |
| Open between: H3-H4 | 15 | 23 | 22 | 55 | 16 | 16 | 15 | 7.4 | 3.2 | 4.2 | 12 | 8.4 | 5.3 | 14 |
| Open between: H2-H3 | 10 | 10 | 13 | 41 | 35 | 15 | 16 | 5.9 | 5.9 | 7.3 | 12 | 16 | 16 | 5.9 |
| Open between: H1-H2 | 12 | 6.6 | 6.6 | 41 | 30 | 16 | 17 | 14 | 16 | 7.9 | 11 | 16 | 14 | 4.0 |
| Open between: C-H1 | 18 | 6.7 | 11 | 27 | 28 | 16 | 12 | 7.5 | 11 | 13 | 32 | 18 | 12 | 5.8 |
| Open between: L1-C | 14 | 4.3 | 5.4 | 15 | 36 | 10 | 17 | 12 | 13 | 18 | 20 | 29 | 12 | 7.6 |
| Open between: L2-L1 | 9.4 | 4.9 | 8.2 | 18 | 31 | 8.2 | 13 | 4.9 | 11 | 16 | 41 | 16 | 16 | 10 |
| Open between: L3-L2 | 5.8 | 2.6 | 2.6 | 16 | 32 | 13 | 11 | 13 | 5.3 | 5.3 | 37 | 32 | 21 | 11 |
| Open between: L4-L3 | 8.6 | 16 | 1.8 | 21 | 8.9 | 5.4 | 11 | 12 | 3.6 | 7.1 | 12 | 48 | 39 | 12 |
| Open between: L5-L4 | 3.7 | 0.0 | 4.2 | 17 | 21 | 4.2 | 12 | 8.3 | 4.2 | 8.3 | 4.2 | 17 | 58 | 42 |

**camarilla, ES: % of weeks the level was the furthest Tue-Fri / % of its Tue-Fri touches where it was, by its own Monday touch**

| | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all weeks | 11 / 100 | 30 / 74 | 26 / 40 | 12 / 17 | 14 / 18 | 9.2 / 12 | 8.6 / 12 | 10 / 16 | 21 / 36 | 21 / 54 | 16 / 96 |
| touched Monday | - | 38 / 52 | 24 / 29 | 12 / 15 | 14 / 18 | 8.2 / 11 | 9.3 / 12 | 10 / 13 | 21 / 26 | 32 / 39 | - |
| not touched Monday | 11 / 100 | 29 / 76 | 27 / 47 | 12 / 19 | 13 / 20 | 14 / 23 | 7.1 / 13 | 10 / 19 | 21 / 42 | 20 / 59 | 16 / 99 |

**floor, ES: after the first Tue-Fri touch, to Friday 17:00 (moves in prior-week ranges)**

| level | touches | reached next out | reached next back | next out first | next back first | neither | Friday close beyond | move through: median / p75 | move back: median / p75 | was the furthest |
|---|---|---|---|---|---|---|---|---|---|---|
| R2 | 104 | 16 | 26 | 14 | 24 | 62 | 58 | 0.19 / 0.41 | 0.17 / 0.41 | 84 |
| R1 | 316 | 30 | 24 | 28 | 22 | 50 | 60 | 0.29 / 0.47 | 0.23 / 0.52 | 70 |
| PP | 411 | 47 | 33 | 43 | 30 | 27 | 50 | 0.40 / 0.75 | 0.36 / 0.65 | 53 |
| S1 | 259 | 38 | 49 | 32 | 43 | 25 | 44 | 0.37 / 0.78 | 0.45 / 0.74 | 62 |
| S2 | 109 | 48 | 53 | 39 | 44 | 17 | 48 | 0.47 / 0.84 | 0.56 / 0.91 | 52 |
| S3 | 47 | 8.5 | 43 | 8.5 | 43 | 49 | 47 | 0.38 / 0.62 | 0.42 / 0.94 | 91 |

**floor, ES: % of first Tue-Fri touches where the next level out came before the next level back, by condition (- = fewer than 20 touches)**

| condition | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|
| All touches | - | 14 | 28 | 43 | 32 | 39 | 8.5 |
| Level touched Monday: yes | - | - | 43 | 41 | 42 | - | - |
| Level touched Monday: no | - | 14 | 25 | 46 | 28 | 32 | 8.7 |
| Touched on: Tue | - | - | 38 | 47 | 42 | 36 | - |
| Touched on: Wed | - | 21 | 32 | 46 | 26 | - | - |
| Touched on: Thu | - | 15 | 16 | 30 | 24 | 38 | - |
| Touched on: Fri | - | 2.7 | 7.3 | 12 | 17 | 35 | 0.0 |
| Monday: up > 0.10 range | - | 12 | 30 | 47 | 32 | 44 | - |
| Monday: up < 0.10 | - | - | 25 | 43 | 32 | - | - |
| Monday: down < 0.10 | - | - | 29 | 39 | 26 | - | - |
| Monday: down > 0.10 range | - | - | 25 | 42 | 33 | 38 | 9.1 |
| vs prior month: above high | - | 32 | 28 | 34 | 21 | - | - |
| vs prior month: upper half | - | - | 31 | 44 | 41 | 39 | - |
| vs prior month: lower half | - | - | 33 | 51 | 33 | - | - |
| vs prior month: below low | - | - | - | - | - | - | - |
| vs prior week: above high | - | 6.7 | 37 | 45 | - | - | - |
| vs prior week: upper half | - | 21 | 27 | 44 | 26 | 41 | - |
| vs prior week: lower half | - | - | 22 | 41 | 39 | 28 | - |
| vs prior week: below low | - | - | - | 46 | 42 | 47 | - |

**camarilla, ES: after the first Tue-Fri touch, to Friday 17:00 (moves in prior-week ranges)**

| level | touches | reached next out | reached next back | next out first | next back first | neither | Friday close beyond | move through: median / p75 | move back: median / p75 | was the furthest |
|---|---|---|---|---|---|---|---|---|---|---|
| H5 | 71 | - | 20 | - | - | - | 59 | 0.21 / 0.44 | 0.16 / 0.35 | 100 |
| H4 | 263 | 26 | 38 | 21 | 35 | 43 | 61 | 0.27 / 0.47 | 0.22 / 0.48 | 74 |
| H3 | 424 | 60 | 72 | 36 | 59 | 5.0 | 53 | 0.30 / 0.56 | 0.29 / 0.59 | 40 |
| H2 | 465 | 83 | 78 | 51 | 48 | 1.5 | 54 | 0.32 / 0.58 | 0.29 / 0.62 | 17 |
| H1 | 492 | 82 | 80 | 49 | 50 | 0.8 | 52 | 0.32 / 0.65 | 0.36 / 0.62 | 18 |
| C | 481 | 88 | 84 | 53 | 47 | 0.4 | 49 | 0.36 / 0.68 | 0.35 / 0.69 | 12 |
| L1 | 462 | 88 | 88 | 50 | 49 | 0.4 | 51 | 0.39 / 0.74 | 0.35 / 0.65 | 12 |
| L2 | 423 | 84 | 86 | 50 | 49 | 0.2 | 49 | 0.38 / 0.72 | 0.36 / 0.66 | 16 |
| L3 | 371 | 64 | 82 | 32 | 66 | 2.4 | 46 | 0.39 / 0.75 | 0.40 / 0.67 | 36 |
| L4 | 253 | 46 | 69 | 31 | 57 | 12 | 44 | 0.40 / 0.76 | 0.43 / 0.75 | 54 |
| L5 | 111 | 100 | 56 | - | - | - | 49 | 0.43 / 0.86 | 0.55 / 0.94 | 96 |

**camarilla, ES: % of first Tue-Fri touches where the next level out came before the next level back, by condition (- = fewer than 20 touches)**

| condition | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All touches | - | 21 | 36 | 51 | 49 | 53 | 50 | 50 | 32 | 31 | - |
| Level touched Monday: yes | - | 44 | 48 | 48 | 48 | 55 | 50 | 52 | 42 | 41 | - |
| Level touched Monday: no | - | 19 | 29 | 54 | 52 | 41 | 52 | 49 | 26 | 28 | - |
| Touched on: Tue | - | 40 | 43 | 48 | 47 | 53 | 49 | 52 | 33 | 41 | - |
| Touched on: Wed | - | 22 | 36 | 60 | 60 | 57 | 48 | 44 | 38 | 31 | - |
| Touched on: Thu | - | 8.5 | 26 | 63 | 53 | 51 | 64 | 49 | 28 | 20 | - |
| Touched on: Fri | - | 5.5 | 11 | 36 | 46 | 50 | 52 | 55 | 19 | 12 | - |
| Monday: up > 0.10 range | - | 24 | 48 | 43 | 48 | 48 | 50 | 56 | 23 | 29 | - |
| Monday: up < 0.10 | - | 18 | 33 | 59 | 47 | 59 | 43 | 49 | 18 | 30 | - |
| Monday: down < 0.10 | - | - | 12 | 53 | 47 | 56 | 57 | 46 | 37 | 21 | - |
| Monday: down > 0.10 range | - | 12 | 26 | 59 | 54 | 52 | 51 | 50 | 43 | 35 | - |
| vs prior month: above high | - | 20 | 34 | 48 | 53 | 52 | 41 | 45 | 23 | 25 | - |
| vs prior month: upper half | - | 25 | 39 | 49 | 43 | 57 | 53 | 52 | 32 | 35 | - |
| vs prior month: lower half | - | 36 | 43 | 63 | 56 | 65 | 41 | 50 | 17 | - | - |
| vs prior month: below low | - | - | - | - | - | - | - | - | - | - | - |
| vs prior week: above high | - | 17 | 45 | 47 | 51 | 41 | 47 | 44 | 18 | - | - |
| vs prior week: upper half | - | 20 | 36 | 51 | 47 | 54 | 51 | 52 | 26 | 24 | - |
| vs prior week: lower half | - | 29 | 32 | 54 | 49 | 55 | 48 | 50 | 35 | 39 | - |
| vs prior week: below low | - | - | 24 | 58 | 62 | 59 | 57 | 46 | 64 | 45 | - |

#### GC


**floor, GC: % of weeks each level was the furthest reached Tue-Fri (- = fewer than 20 weeks)**

| Tuesday open | % of weeks | none above | R3 | R2 | R1 | PP | S1 | S2 | S3 | none below |
|---|---|---|---|---|---|---|---|---|---|---|
| All weeks | 100 | 37 | 5.8 | 12 | 25 | 41 | 24 | 13 | 3.4 | 38 |
| Monday: up > 0.10 range | 32 | 30 | 14 | 21 | 37 | 39 | 9.4 | 5.6 | 1.1 | 41 |
| Monday: up < 0.10 | 15 | 48 | 0.0 | 13 | 24 | 42 | 22 | 7.1 | 2.4 | 41 |
| Monday: down < 0.10 | 18 | 41 | 3.0 | 9.0 | 23 | 41 | 25 | 15 | 1.0 | 42 |
| Monday: down > 0.10 range | 34 | 37 | 2.1 | 5.8 | 15 | 41 | 37 | 21 | 7.4 | 31 |
| vs prior month: above high | 20 | 40 | 6.9 | 24 | 33 | 38 | 8.6 | 8.6 | 1.7 | 36 |
| vs prior month: upper half | 28 | 35 | 7.2 | 12 | 27 | 42 | 23 | 12 | 6.0 | 36 |
| vs prior month: lower half | 38 | 35 | 3.5 | 12 | 25 | 44 | 25 | 8.8 | 6.2 | 38 |
| vs prior month: below low | 14 | 42 | 2.5 | 5.0 | 20 | 35 | 30 | 10 | 5.0 | 50 |
| vs prior week: above high | 16 | 23 | 17 | 34 | 42 | 26 | 7.0 | 2.3 | 1.2 | 44 |
| vs prior week: upper half | 34 | 47 | 5.8 | 11 | 31 | 52 | 19 | 5.8 | 2.1 | 25 |
| vs prior week: lower half | 40 | 31 | 2.7 | 7.2 | 18 | 42 | 30 | 19 | 2.7 | 48 |
| vs prior week: below low | 10 | 52 | 0.0 | 3.5 | 6.9 | 19 | 40 | 28 | 14 | 31 |
| Open between: R1-R2 | 5.2 | 24 | 31 | 34 | 55 | 31 | 0.0 | 0.0 | 0.0 | 14 |
| Open between: PP-R1 | 42 | 44 | 5.6 | 17 | 32 | 45 | 16 | 5.1 | 1.3 | 32 |
| Open between: S1-PP | 46 | 34 | 2.4 | 6.3 | 16 | 41 | 32 | 19 | 3.2 | 44 |
| Open between: S2-S1 | 5.1 | 21 | 0.0 | 7.1 | 7.1 | 29 | 36 | 32 | 11 | 57 |

**floor, GC: % of weeks the level was the furthest Tue-Fri / % of its Tue-Fri touches where it was, by its own Monday touch**

| | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|
| all weeks | 5.8 / 84 | 12 / 64 | 25 / 61 | 41 / 65 | 24 / 60 | 13 / 79 | 3.4 / 86 |
| touched Monday | - | - | 43 / 55 | 50 / 64 | 31 / 43 | - | - |
| not touched Monday | 5.8 / 86 | 12 / 67 | 23 / 62 | 32 / 66 | 23 / 64 | 13 / 81 | 2.9 / 84 |

**camarilla, GC: % of weeks each level was the furthest reached Tue-Fri (- = fewer than 20 weeks)**

| Tuesday open | % of weeks | none above | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 | none below |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| All weeks | 100 | 11 | 16 | 22 | 23 | 11 | 14 | 12 | 8.5 | 11 | 25 | 21 | 16 | 10 |
| Monday: up > 0.10 range | 32 | 12 | 32 | 34 | 25 | 14 | 14 | 10 | 7.2 | 9.4 | 19 | 8.9 | 6.7 | 7.2 |
| Monday: up < 0.10 | 15 | 11 | 7.1 | 24 | 26 | 15 | 19 | 14 | 13 | 12 | 31 | 16 | 11 | 2.4 |
| Monday: down < 0.10 | 18 | 7.0 | 9.0 | 19 | 25 | 11 | 14 | 15 | 8.0 | 13 | 35 | 20 | 14 | 10 |
| Monday: down > 0.10 range | 34 | 13 | 7.4 | 11 | 19 | 6.8 | 12 | 12 | 7.9 | 11 | 22 | 36 | 28 | 16 |
| vs prior month: above high | 20 | 10 | 24 | 26 | 31 | 12 | 16 | 8.6 | 8.6 | 14 | 26 | 10 | 8.6 | 5.2 |
| vs prior month: upper half | 28 | 13 | 17 | 20 | 29 | 12 | 16 | 8.4 | 4.8 | 10 | 17 | 25 | 16 | 12 |
| vs prior month: lower half | 38 | 10 | 17 | 19 | 23 | 12 | 13 | 12 | 8.0 | 10 | 25 | 23 | 17 | 12 |
| vs prior month: below low | 14 | 7.5 | 7.5 | 20 | 20 | 10 | 18 | 18 | 10 | 12 | 30 | 22 | 12 | 12 |
| vs prior week: above high | 16 | 14 | 35 | 41 | 21 | 13 | 16 | 12 | 7.0 | 8.1 | 19 | 4.7 | 7.0 | 3.5 |
| vs prior week: upper half | 34 | 10 | 16 | 21 | 30 | 10 | 12 | 12 | 10 | 12 | 30 | 21 | 10 | 8.5 |
| vs prior week: lower half | 40 | 9.0 | 10 | 19 | 20 | 13 | 16 | 14 | 8.6 | 11 | 23 | 25 | 20 | 10 |
| vs prior week: below low | 10 | 19 | 5.2 | 5.2 | 16 | 8.6 | 12 | 3.5 | 6.9 | 12 | 22 | 33 | 34 | 22 |
| Open between: H4-H5 | 4.3 | 17 | 83 | 38 | 8.3 | 8.3 | 8.3 | 8.3 | 0.0 | 0.0 | 17 | 4.2 | 0.0 | 8.3 |
| Open between: H3-H4 | 7.8 | 21 | 33 | 47 | 14 | 7.0 | 19 | 9.3 | 4.7 | 4.7 | 19 | 4.7 | 7.0 | 12 |
| Open between: H2-H3 | 9.0 | 4.0 | 22 | 34 | 40 | 18 | 20 | 4.0 | 4.0 | 8.0 | 22 | 6.0 | 12 | 6.0 |
| Open between: H1-H2 | 14 | 6.5 | 17 | 27 | 30 | 19 | 13 | 16 | 12 | 14 | 21 | 14 | 7.8 | 2.6 |
| Open between: C-H1 | 13 | 12 | 8.1 | 23 | 26 | 15 | 16 | 11 | 16 | 12 | 28 | 19 | 9.5 | 4.0 |
| Open between: L1-C | 16 | 6.6 | 6.6 | 16 | 24 | 12 | 18 | 16 | 7.7 | 14 | 37 | 19 | 13 | 8.8 |
| Open between: L2-L1 | 12 | 5.9 | 8.8 | 10 | 28 | 5.9 | 15 | 15 | 12 | 13 | 35 | 28 | 18 | 5.9 |
| Open between: L3-L2 | 7.4 | 7.3 | 15 | 7.3 | 12 | 7.3 | 15 | 12 | 12 | 12 | 29 | 37 | 27 | 7.3 |
| Open between: L4-L3 | 10 | 14 | 7.1 | 12 | 18 | 8.9 | 7.1 | 12 | 1.8 | 8.9 | 8.9 | 54 | 20 | 27 |
| Open between: L5-L4 | 4.5 | 28 | 0.0 | 16 | 4.0 | 0.0 | 4.0 | 8.0 | 4.0 | 8.0 | 8.0 | 20 | 72 | 28 |

**camarilla, GC: % of weeks the level was the furthest Tue-Fri / % of its Tue-Fri touches where it was, by its own Monday touch**

| | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| all weeks | 16 / 97 | 22 / 60 | 23 / 41 | 11 / 18 | 14 / 20 | 12 / 16 | 8.5 / 12 | 11 / 16 | 25 / 41 | 21 / 59 | 16 / 99 |
| touched Monday | - | 33 / 40 | 22 / 29 | 14 / 18 | 14 / 18 | 12 / 16 | 7.7 / 10 | 11 / 14 | 22 / 29 | 34 / 47 | - |
| not touched Monday | 15 / 100 | 21 / 64 | 23 / 47 | 9.3 / 18 | 15 / 25 | 12 / 21 | 10 / 18 | 10 / 18 | 26 / 49 | 20 / 61 | 15 / 100 |

**floor, GC: after the first Tue-Fri touch, to Friday 17:00 (moves in prior-week ranges)**

| level | touches | reached next out | reached next back | next out first | next back first | neither | Friday close beyond | move through: median / p75 | move back: median / p75 | was the furthest |
|---|---|---|---|---|---|---|---|---|---|---|
| R3 | 38 | 16 | 26 | 16 | 26 | 58 | 53 | 0.39 / 0.72 | 0.34 / 0.62 | 84 |
| R2 | 106 | 36 | 42 | 33 | 35 | 32 | 50 | 0.40 / 0.68 | 0.31 / 0.68 | 64 |
| R1 | 227 | 39 | 30 | 36 | 26 | 37 | 52 | 0.36 / 0.64 | 0.34 / 0.57 | 61 |
| PP | 347 | 35 | 32 | 35 | 28 | 38 | 47 | 0.28 / 0.61 | 0.34 / 0.68 | 65 |
| S1 | 219 | 40 | 29 | 35 | 27 | 38 | 49 | 0.38 / 0.66 | 0.28 / 0.57 | 60 |
| S2 | 90 | 21 | 30 | 21 | 30 | 49 | 40 | 0.29 / 0.48 | 0.28 / 0.58 | 79 |
| S3 | 22 | 14 | 18 | 14 | 18 | 68 | 50 | 0.60 / 0.84 | 0.13 / 0.48 | 86 |

**floor, GC: % of first Tue-Fri touches where the next level out came before the next level back, by condition (- = fewer than 20 touches)**

| condition | R3 | R2 | R1 | PP | S1 | S2 | S3 |
|---|---|---|---|---|---|---|---|
| All touches | 16 | 33 | 36 | 35 | 35 | 21 | 14 |
| Level touched Monday: yes | - | - | 41 | 36 | 55 | - | - |
| Level touched Monday: no | 14 | 31 | 35 | 33 | 30 | 19 | - |
| Touched on: Tue | - | 40 | 41 | 42 | 46 | 30 | - |
| Touched on: Wed | - | 48 | 36 | 31 | 36 | 28 | - |
| Touched on: Thu | - | 40 | 43 | 8.1 | 20 | 12 | - |
| Touched on: Fri | - | 7.1 | 10 | 10 | 4.5 | - | - |
| Monday: up > 0.10 range | 19 | 41 | 40 | 34 | 34 | - | - |
| Monday: up < 0.10 | - | - | 32 | 26 | 30 | - | - |
| Monday: down < 0.10 | - | - | 34 | 36 | 39 | - | - |
| Monday: down > 0.10 range | - | - | 30 | 38 | 34 | 26 | - |
| vs prior month: above high | - | 29 | 36 | 33 | - | - | - |
| vs prior month: upper half | - | - | 30 | 35 | 41 | - | - |
| vs prior month: lower half | - | - | 35 | 38 | 36 | 50 | - |
| vs prior month: below low | - | - | - | - | - | - | - |
| vs prior week: above high | - | 33 | 43 | 29 | - | - | - |
| vs prior week: upper half | - | 38 | 34 | 32 | 22 | - | - |
| vs prior week: lower half | - | 27 | 32 | 39 | 39 | 12 | - |
| vs prior week: below low | - | - | - | - | 44 | 33 | - |

**camarilla, GC: after the first Tue-Fri touch, to Friday 17:00 (moves in prior-week ranges)**

| level | touches | reached next out | reached next back | next out first | next back first | neither | Friday close beyond | move through: median / p75 | move back: median / p75 | was the furthest |
|---|---|---|---|---|---|---|---|---|---|---|
| H5 | 89 | 100 | 35 | - | - | - | 55 | 0.34 / 0.72 | 0.26 / 0.58 | 97 |
| H4 | 202 | 40 | 51 | 34 | 45 | 21 | 54 | 0.35 / 0.67 | 0.30 / 0.62 | 60 |
| H3 | 315 | 59 | 80 | 34 | 64 | 2.5 | 50 | 0.33 / 0.67 | 0.30 / 0.55 | 41 |
| H2 | 354 | 82 | 86 | 47 | 51 | 2.0 | 51 | 0.31 / 0.62 | 0.30 / 0.60 | 18 |
| H1 | 392 | 80 | 85 | 48 | 52 | 0.8 | 48 | 0.32 / 0.59 | 0.31 / 0.62 | 20 |
| C | 406 | 84 | 81 | 52 | 48 | 0.0 | 50 | 0.32 / 0.59 | 0.34 / 0.61 | 16 |
| L1 | 392 | 88 | 81 | 53 | 47 | 0.0 | 51 | 0.31 / 0.59 | 0.32 / 0.62 | 12 |
| L2 | 372 | 84 | 82 | 50 | 49 | 0.8 | 49 | 0.30 / 0.65 | 0.32 / 0.59 | 16 |
| L3 | 331 | 59 | 80 | 33 | 66 | 1.2 | 49 | 0.32 / 0.70 | 0.34 / 0.59 | 41 |
| L4 | 200 | 41 | 54 | 34 | 48 | 18 | 48 | 0.37 / 0.62 | 0.32 / 0.58 | 59 |
| L5 | 89 | 50 | 31 | - | - | - | 39 | 0.27 / 0.50 | 0.32 / 0.58 | 99 |

**camarilla, GC: % of first Tue-Fri touches where the next level out came before the next level back, by condition (- = fewer than 20 touches)**

| condition | H5 | H4 | H3 | H2 | H1 | C | L1 | L2 | L3 | L4 | L5 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All touches | - | 34 | 34 | 47 | 48 | 52 | 53 | 50 | 33 | 34 | - |
| Level touched Monday: yes | - | 49 | 52 | 44 | 48 | 51 | 54 | 52 | 47 | 44 | - |
| Level touched Monday: no | - | 31 | 23 | 50 | 46 | 56 | 49 | 48 | 25 | 31 | - |
| Touched on: Tue | - | 34 | 38 | 48 | 50 | 52 | 52 | 49 | 37 | 49 | - |
| Touched on: Wed | - | 29 | 31 | 40 | 44 | 52 | 48 | 58 | 34 | 25 | - |
| Touched on: Thu | - | 52 | 31 | 58 | 44 | 53 | 53 | 68 | 9.1 | 20 | - |
| Touched on: Fri | - | 18 | 19 | 38 | - | - | - | 27 | - | - | - |
| Monday: up > 0.10 range | - | 39 | 45 | 43 | 49 | 55 | 48 | 51 | 24 | 29 | - |
| Monday: up < 0.10 | - | 15 | 33 | 44 | 45 | 55 | 50 | 41 | 27 | 35 | - |
| Monday: down < 0.10 | - | 32 | 19 | 52 | 50 | 48 | 53 | 46 | 22 | 41 | - |
| Monday: down > 0.10 range | - | 32 | 23 | 54 | 46 | 50 | 57 | 56 | 43 | 32 | - |
| vs prior month: above high | - | 37 | 38 | 40 | 42 | 59 | 51 | 55 | 22 | - | - |
| vs prior month: upper half | - | 37 | 23 | 41 | 46 | 68 | 49 | 50 | 48 | 35 | - |
| vs prior month: lower half | - | 35 | 34 | 45 | 51 | 47 | 63 | 50 | 32 | 36 | - |
| vs prior month: below low | - | - | - | 40 | 56 | 44 | 52 | 54 | 46 | - | - |
| vs prior week: above high | - | 34 | 51 | 43 | 44 | 41 | 41 | 42 | 23 | - | - |
| vs prior week: upper half | - | 36 | 30 | 52 | 54 | 55 | 47 | 49 | 21 | 21 | - |
| vs prior week: lower half | - | 29 | 31 | 44 | 44 | 49 | 60 | 51 | 39 | 39 | - |
| vs prior week: below low | - | - | - | 50 | 44 | 72 | 52 | 56 | 49 | 34 | - |

### 1.14 Weekly levels, Tuesday to Friday: when the furthest level is reached, by condition

`weekly_tf_timing.py`. The weekly counterpart of 1.10, with the split and conditions of 1.12 / 1.13: the furthest
level on each side of the Tuesday open (Monday 18:00), timed at its first Tue-Fri touch. The Tue-Fri high / low is
given for comparison.

- **Day columns** are sessions (Tue = Monday 18:00 - Tuesday 17:00).
- **"By ... close"** = by 17:00 that day.
- **Median times** are calendar day and clock, so "Wed 00:00" and "Tue 22:00" fall in the Wednesday session.
- **"Already touched Monday"** = the furthest level was touched in the Monday session too, the counterpart of
  1.10's "touched overnight".
- Cells with fewer than 20 weeks are "-".

2023+ and the day / time-of-day shares for every condition: `results/weekly_tf_time.csv`,
`results/weekly_tf_time_summary.txt`.

#### NQ

**NQ: first Tue-Fri touch of the furthest Tue-Fri level, and the Tue-Fri high / low for reference (%)**

| | weeks | median | by Tue close | by Wed close | by Thu close | Tue | Wed | Thu | Fri | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| floor furthest level, either side | 900 | Wed 11:15 | 38 | 60 | 80 | 38 | 22 | 20 | 20 | 20 | 11 | 6.3 | 32 | 25 | 4.8 |
| camarilla furthest level, either side | 1,265 | Wed 09:54 | 40 | 61 | 80 | 40 | 21 | 19 | 20 | 20 | 14 | 8.1 | 33 | 22 | 3.3 |
| Tue-Fri high | 711 | Thu 10:02 | 26 | 41 | 59 | 26 | 15 | 18 | 41 | 17 | 12 | 7.2 | 27 | 27 | 11 |
| Tue-Fri low | 711 | Wed 10:47 | 40 | 56 | 73 | 40 | 16 | 17 | 27 | 20 | 11 | 5.5 | 32 | 25 | 6.8 |

**floor, NQ: by which level was the furthest (either side of the Tuesday open)**

| furthest level | weeks | median | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|
| R3 | 24 | Thu 15:36 | 4.2 | 17 | 54 |
| R2 | 90 | Thu 05:30 | 8.9 | 42 | 73 |
| R1 | 259 | Wed 10:14 | 39 | 63 | 82 |
| PP | 244 | Tue 12:10 | 59 | 75 | 90 |
| S1 | 166 | Wed 10:07 | 40 | 66 | 84 |
| S2 | 72 | Wed 23:16 | 22 | 46 | 71 |
| S3 | 42 | Thu 22:15 | 10 | 21 | 50 |

**camarilla, NQ: by which level was the furthest (either side of the Tuesday open)**

| furthest level | weeks | median | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|
| H5 | 87 | Thu 02:09 | 11 | 39 | 69 |
| H4 | 211 | Wed 14:53 | 32 | 53 | 81 |
| H3 | 186 | Wed 08:30 | 41 | 65 | 77 |
| H2 | 83 | Tue 18:08 | 49 | 65 | 78 |
| H1 | 65 | Tue 11:09 | 63 | 74 | 88 |
| C | 79 | Tue 19:10 | 49 | 68 | 81 |
| L1 | 71 | Tue 14:28 | 52 | 75 | 87 |
| L2 | 75 | Tue 12:07 | 60 | 77 | 88 |
| L3 | 140 | Tue 20:28 | 49 | 68 | 81 |
| L4 | 161 | Wed 10:46 | 34 | 60 | 81 |
| L5 | 107 | Wed 21:13 | 24 | 50 | 74 |

**floor, NQ: first Tue-Fri touch of the furthest level above / below the Tuesday open, by condition (median; % by Tue close; % by Wed close; - = fewer than 20 weeks)**

| condition | above: median | by Tue close | by Wed close | below: median | by Tue close | by Wed close |
|---|---|---|---|---|---|---|
| All weeks | Wed 11:42 | 35 | 58 | Wed 10:40 | 41 | 62 |
| Furthest level already touched Monday: yes | Tue 08:29 | 73 | 84 | Tue 09:32 | 76 | 89 |
| Furthest level already touched Monday: no | Wed 15:49 | 26 | 52 | Wed 16:05 | 27 | 51 |
| Monday: up > 0.10 range | Wed 10:16 | 39 | 66 | Wed 12:28 | 36 | 61 |
| Monday: up < 0.10 | Wed 14:31 | 31 | 51 | Wed 14:06 | 34 | 56 |
| Monday: down < 0.10 | Wed 16:32 | 24 | 50 | Wed 11:38 | 38 | 52 |
| Monday: down > 0.10 range | Wed 13:05 | 37 | 54 | Tue 13:55 | 52 | 69 |
| vs prior month: above high | Wed 15:26 | 28 | 54 | Wed 10:49 | 41 | 68 |
| vs prior month: upper half | Wed 11:11 | 35 | 59 | Wed 10:16 | 41 | 60 |
| vs prior month: lower half | Wed 10:20 | 40 | 67 | Tue 22:24 | 46 | 68 |
| vs prior month: below low | Wed 10:18 | 37 | 59 | Wed 19:40 | 26 | 43 |
| vs prior week: above high | Wed 10:55 | 35 | 60 | Wed 13:13 | 33 | 64 |
| vs prior week: upper half | Wed 14:42 | 30 | 54 | Wed 10:00 | 41 | 61 |
| vs prior week: lower half | Wed 06:05 | 46 | 66 | Wed 11:16 | 42 | 60 |
| vs prior week: below low | Wed 20:58 | 27 | 48 | Wed 06:49 | 47 | 65 |
| Open between: R1-R2 | Thu 10:16 | 13 | 43 | Tue 09:32 | 65 | 83 |
| Open between: PP-R1 | Wed 12:27 | 31 | 57 | Wed 12:15 | 38 | 59 |
| Open between: S1-PP | Wed 09:34 | 44 | 62 | Wed 10:54 | 43 | 64 |
| Open between: S2-S1 | Wed 14:50 | 37 | 54 | Wed 10:31 | 38 | 58 |

**camarilla, NQ: first Tue-Fri touch of the furthest level above / below the Tuesday open, by condition (median; % by Tue close; % by Wed close; - = fewer than 20 weeks)**

| condition | above: median | by Tue close | by Wed close | below: median | by Tue close | by Wed close |
|---|---|---|---|---|---|---|
| All weeks | Wed 10:39 | 36 | 58 | Wed 08:31 | 44 | 65 |
| Furthest level already touched Monday: yes | Tue 11:15 | 63 | 79 | Tue 10:24 | 65 | 79 |
| Furthest level already touched Monday: no | Wed 16:00 | 28 | 51 | Wed 12:02 | 32 | 57 |
| Monday: up > 0.10 range | Wed 07:55 | 43 | 65 | Wed 13:41 | 31 | 54 |
| Monday: up < 0.10 | Wed 08:08 | 39 | 60 | Wed 03:44 | 46 | 67 |
| Monday: down < 0.10 | Wed 10:25 | 34 | 57 | Wed 09:30 | 42 | 67 |
| Monday: down > 0.10 range | Thu 03:21 | 28 | 48 | Tue 10:45 | 62 | 78 |
| vs prior month: above high | Wed 10:06 | 40 | 59 | Wed 10:44 | 37 | 62 |
| vs prior month: upper half | Wed 10:58 | 38 | 58 | Wed 08:30 | 45 | 63 |
| vs prior month: lower half | Wed 10:48 | 39 | 62 | Tue 22:13 | 46 | 65 |
| vs prior month: below low | Wed 10:08 | 41 | 62 | Wed 13:05 | 33 | 52 |
| vs prior week: above high | Wed 05:10 | 39 | 60 | Wed 10:44 | 33 | 58 |
| vs prior week: upper half | Wed 10:17 | 38 | 60 | Wed 08:36 | 42 | 64 |
| vs prior week: lower half | Wed 10:32 | 37 | 60 | Tue 15:59 | 50 | 68 |
| vs prior week: below low | Thu 10:06 | 23 | 41 | Tue 09:46 | 58 | 81 |
| Open between: H3-H4 | Wed 00:00 | 46 | 68 | Wed 11:36 | 28 | 55 |
| Open between: H2-H3 | Wed 12:10 | 40 | 60 | Wed 15:24 | 27 | 51 |
| Open between: H1-H2 | Wed 07:45 | 43 | 62 | Wed 13:35 | 37 | 56 |
| Open between: C-H1 | Wed 09:32 | 37 | 60 | Wed 03:22 | 46 | 69 |
| Open between: L1-C | Wed 10:25 | 32 | 58 | Wed 09:38 | 45 | 67 |
| Open between: L2-L1 | Wed 10:14 | 37 | 56 | Tue 14:38 | 53 | 69 |
| Open between: L3-L2 | Thu 10:06 | 24 | 45 | Tue 08:55 | 71 | 85 |
| Open between: L4-L3 | Thu 06:17 | 26 | 45 | Tue 12:15 | 56 | 76 |
| Open between: L5-L4 | Thu 09:30 | 27 | 46 | Tue 09:28 | 67 | 86 |

#### ES

**ES: first Tue-Fri touch of the furthest Tue-Fri level, and the Tue-Fri high / low for reference (%)**

| | weeks | median | by Tue close | by Wed close | by Thu close | Tue | Wed | Thu | Fri | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| floor furthest level, either side | 811 | Wed 12:32 | 36 | 57 | 79 | 36 | 21 | 22 | 21 | 21 | 16 | 7.1 | 25 | 27 | 4.4 |
| camarilla furthest level, either side | 1,165 | Wed 10:30 | 39 | 59 | 80 | 39 | 20 | 21 | 20 | 21 | 15 | 8.6 | 29 | 24 | 2.9 |
| Tue-Fri high | 652 | Thu 10:05 | 25 | 39 | 58 | 25 | 14 | 19 | 42 | 17 | 12 | 7.8 | 24 | 28 | 11 |
| Tue-Fri low | 652 | Wed 13:18 | 37 | 54 | 73 | 37 | 17 | 19 | 27 | 21 | 12 | 5.8 | 28 | 27 | 6.3 |

**floor, ES: by which level was the furthest (either side of the Tuesday open)**

| furthest level | weeks | median | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|
| R2 | 87 | Thu 12:04 | 11 | 31 | 59 |
| R1 | 222 | Wed 11:55 | 34 | 59 | 83 |
| PP | 218 | Tue 11:50 | 59 | 77 | 90 |
| S1 | 160 | Wed 11:00 | 36 | 61 | 85 |
| S2 | 57 | Thu 03:38 | 30 | 40 | 74 |
| S3 | 43 | Fri 03:14 | 7.0 | 16 | 44 |

**camarilla, ES: by which level was the furthest (either side of the Tuesday open)**

| furthest level | weeks | median | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|
| H5 | 71 | Thu 10:35 | 11 | 34 | 58 |
| H4 | 194 | Wed 23:22 | 23 | 46 | 73 |
| H3 | 171 | Wed 03:11 | 46 | 66 | 84 |
| H2 | 80 | Tue 14:01 | 52 | 66 | 75 |
| H1 | 89 | Wed 01:59 | 48 | 66 | 82 |
| C | 60 | Tue 15:53 | 53 | 72 | 87 |
| L1 | 56 | Tue 09:50 | 68 | 84 | 91 |
| L2 | 66 | Tue 12:24 | 62 | 82 | 91 |
| L3 | 134 | Wed 09:32 | 44 | 65 | 85 |
| L4 | 137 | Wed 13:53 | 31 | 56 | 83 |
| L5 | 107 | Thu 08:36 | 24 | 42 | 76 |

**floor, ES: first Tue-Fri touch of the furthest level above / below the Tuesday open, by condition (median; % by Tue close; % by Wed close; - = fewer than 20 weeks)**

| condition | above: median | by Tue close | by Wed close | below: median | by Tue close | by Wed close |
|---|---|---|---|---|---|---|
| All weeks | Wed 14:10 | 35 | 57 | Wed 11:39 | 38 | 57 |
| Furthest level already touched Monday: yes | Tue 07:28 | 72 | 85 | Tue 07:32 | 73 | 82 |
| Furthest level already touched Monday: no | Wed 19:25 | 24 | 49 | Wed 20:48 | 27 | 49 |
| Monday: up > 0.10 range | Wed 11:43 | 35 | 61 | Wed 09:42 | 40 | 59 |
| Monday: up < 0.10 | Wed 14:50 | 34 | 55 | Wed 20:30 | 28 | 49 |
| Monday: down < 0.10 | Thu 01:06 | 31 | 47 | Wed 12:00 | 37 | 58 |
| Monday: down > 0.10 range | Wed 15:09 | 36 | 55 | Wed 10:30 | 42 | 60 |
| vs prior month: above high | Wed 12:32 | 28 | 57 | Wed 14:04 | 36 | 54 |
| vs prior month: upper half | Wed 16:22 | 30 | 51 | Wed 10:30 | 38 | 60 |
| vs prior month: lower half | Wed 11:36 | 32 | 63 | Wed 15:58 | 39 | 55 |
| vs prior month: below low | Wed 12:57 | 45 | 60 | - | - | - |
| vs prior week: above high | Wed 15:26 | 35 | 52 | Wed 11:02 | 33 | 59 |
| vs prior week: upper half | Wed 15:28 | 29 | 54 | Wed 11:12 | 36 | 58 |
| vs prior week: lower half | Wed 11:48 | 40 | 60 | Wed 11:53 | 46 | 58 |
| vs prior week: below low | Wed 11:04 | 41 | 67 | Wed 22:23 | 29 | 46 |
| Open between: PP-R1 | Wed 16:55 | 28 | 50 | Wed 11:39 | 37 | 58 |
| Open between: S1-PP | Wed 08:54 | 42 | 63 | Wed 13:24 | 39 | 54 |
| Open between: S2-S1 | Wed 09:37 | 48 | 66 | - | - | - |

**camarilla, ES: first Tue-Fri touch of the furthest level above / below the Tuesday open, by condition (median; % by Tue close; % by Wed close; - = fewer than 20 weeks)**

| condition | above: median | by Tue close | by Wed close | below: median | by Tue close | by Wed close |
|---|---|---|---|---|---|---|
| All weeks | Wed 14:02 | 34 | 55 | Wed 08:36 | 44 | 64 |
| Furthest level already touched Monday: yes | Tue 09:32 | 67 | 80 | Tue 10:03 | 66 | 80 |
| Furthest level already touched Monday: no | Wed 21:55 | 24 | 47 | Wed 14:44 | 32 | 54 |
| Monday: up > 0.10 range | Wed 10:00 | 40 | 64 | Wed 10:12 | 40 | 60 |
| Monday: up < 0.10 | Wed 10:18 | 39 | 54 | Wed 10:08 | 39 | 62 |
| Monday: down < 0.10 | Wed 13:19 | 38 | 52 | Wed 03:24 | 46 | 67 |
| Monday: down > 0.10 range | Thu 03:52 | 21 | 45 | Tue 14:18 | 53 | 68 |
| vs prior month: above high | Wed 10:04 | 39 | 60 | Wed 10:10 | 40 | 61 |
| vs prior month: upper half | Wed 19:05 | 35 | 50 | Wed 09:31 | 44 | 63 |
| vs prior month: lower half | Wed 10:31 | 35 | 61 | Tue 23:38 | 49 | 62 |
| vs prior month: below low | Wed 14:02 | 42 | 54 | Wed 15:07 | 33 | 57 |
| vs prior week: above high | Wed 13:34 | 38 | 57 | Wed 10:07 | 39 | 63 |
| vs prior week: upper half | Wed 12:37 | 38 | 55 | Wed 09:32 | 42 | 63 |
| vs prior week: lower half | Wed 15:07 | 30 | 54 | Tue 20:20 | 49 | 63 |
| vs prior week: below low | Wed 15:32 | 20 | 52 | Tue 16:33 | 51 | 69 |
| Open between: H3-H4 | Wed 11:52 | 37 | 62 | Wed 10:44 | 33 | 60 |
| Open between: H2-H3 | Tue 15:55 | 51 | 72 | Wed 22:46 | 30 | 48 |
| Open between: H1-H2 | Wed 09:14 | 38 | 66 | Tue 16:01 | 51 | 64 |
| Open between: C-H1 | Wed 20:10 | 33 | 49 | Wed 07:14 | 42 | 70 |
| Open between: L1-C | Wed 10:42 | 39 | 55 | Wed 10:10 | 44 | 62 |
| Open between: L2-L1 | Wed 21:38 | 26 | 48 | Tue 14:31 | 51 | 67 |
| Open between: L3-L2 | Thu 10:25 | 22 | 41 | Tue 12:10 | 59 | 65 |
| Open between: L4-L3 | Thu 07:00 | 21 | 45 | Tue 11:43 | 57 | 69 |

#### GC

**GC: first Tue-Fri touch of the furthest Tue-Fri level, and the Tue-Fri high / low for reference (%)**

| | weeks | median | by Tue close | by Wed close | by Thu close | Tue | Wed | Thu | Fri | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| floor furthest level, either side | 694 | Wed 09:32 | 38 | 60 | 81 | 38 | 22 | 21 | 19 | 30 | 16 | 18 | 23 | 12 | 1.1 |
| camarilla furthest level, either side | 994 | Wed 08:14 | 42 | 64 | 83 | 42 | 22 | 19 | 17 | 29 | 17 | 19 | 24 | 10 | 1.2 |
| Tue-Fri high | 555 | Wed 18:16 | 34 | 50 | 69 | 34 | 16 | 19 | 31 | 29 | 15 | 15 | 22 | 16 | 3.8 |
| Tue-Fri low | 555 | Wed 14:20 | 33 | 52 | 73 | 33 | 19 | 21 | 27 | 27 | 15 | 21 | 21 | 14 | 1.4 |

**floor, GC: by which level was the furthest (either side of the Tuesday open)**

| furthest level | weeks | median | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|
| R3 | 32 | Thu 10:50 | 6.2 | 28 | 56 |
| R2 | 68 | Thu 08:30 | 22 | 40 | 62 |
| R1 | 138 | Wed 09:26 | 37 | 62 | 80 |
| PP | 225 | Tue 10:19 | 56 | 77 | 92 |
| S1 | 132 | Wed 08:44 | 40 | 60 | 85 |
| S2 | 71 | Thu 01:45 | 20 | 45 | 77 |

**camarilla, GC: by which level was the furthest (either side of the Tuesday open)**

| furthest level | weeks | median | by Tue close | by Wed close | by Thu close |
|---|---|---|---|---|---|
| H5 | 86 | Wed 21:30 | 20 | 47 | 71 |
| H4 | 121 | Wed 09:22 | 33 | 64 | 79 |
| H3 | 128 | Wed 08:46 | 41 | 60 | 80 |
| H2 | 63 | Tue 10:19 | 54 | 70 | 81 |
| H1 | 79 | Tue 10:03 | 59 | 78 | 91 |
| C | 67 | Tue 08:15 | 64 | 79 | 93 |
| L1 | 47 | Tue 06:42 | 66 | 85 | 94 |
| L2 | 60 | Tue 12:16 | 52 | 58 | 70 |
| L3 | 137 | Tue 20:50 | 46 | 72 | 91 |
| L4 | 118 | Wed 09:23 | 31 | 59 | 88 |
| L5 | 88 | Thu 04:27 | 24 | 42 | 75 |

**floor, GC: first Tue-Fri touch of the furthest level above / below the Tuesday open, by condition (median; % by Tue close; % by Wed close; - = fewer than 20 weeks)**

| condition | above: median | by Tue close | by Wed close | below: median | by Tue close | by Wed close |
|---|---|---|---|---|---|---|
| All weeks | Wed 09:44 | 37 | 58 | Wed 08:49 | 38 | 62 |
| Furthest level already touched Monday: yes | Tue 05:35 | 72 | 82 | Tue 09:40 | 64 | 84 |
| Furthest level already touched Monday: no | Wed 18:12 | 25 | 49 | Wed 14:16 | 30 | 54 |
| Monday: up > 0.10 range | Wed 08:29 | 40 | 60 | Wed 09:28 | 36 | 61 |
| Monday: up < 0.10 | Wed 13:20 | 27 | 57 | Wed 13:43 | 32 | 60 |
| Monday: down < 0.10 | Wed 12:34 | 27 | 53 | Wed 10:52 | 34 | 53 |
| Monday: down > 0.10 range | Wed 08:51 | 44 | 59 | Wed 08:21 | 44 | 66 |
| vs prior month: above high | Wed 02:09 | 40 | 63 | Tue 21:40 | 43 | 73 |
| vs prior month: upper half | Wed 10:05 | 46 | 59 | Wed 10:00 | 36 | 58 |
| vs prior month: lower half | Wed 10:22 | 29 | 58 | Wed 10:01 | 34 | 67 |
| vs prior month: below low | Wed 08:44 | 43 | 61 | Tue 22:04 | 50 | 60 |
| vs prior week: above high | Wed 02:43 | 41 | 61 | Wed 15:00 | 27 | 52 |
| vs prior week: upper half | Wed 21:02 | 33 | 49 | Tue 20:06 | 49 | 72 |
| vs prior week: lower half | Wed 08:53 | 39 | 62 | Wed 15:04 | 29 | 52 |
| vs prior week: below low | Wed 14:41 | 36 | 57 | Wed 07:50 | 42 | 65 |
| Open between: R1-R2 | Tue 23:02 | 45 | 55 | Tue 15:34 | 52 | 72 |
| Open between: PP-R1 | Wed 17:00 | 29 | 50 | Tue 22:54 | 44 | 70 |
| Open between: S1-PP | Wed 09:05 | 41 | 63 | Wed 15:49 | 32 | 50 |

**camarilla, GC: first Tue-Fri touch of the furthest level above / below the Tuesday open, by condition (median; % by Tue close; % by Wed close; - = fewer than 20 weeks)**

| condition | above: median | by Tue close | by Wed close | below: median | by Tue close | by Wed close |
|---|---|---|---|---|---|---|
| All weeks | Wed 08:30 | 42 | 63 | Wed 08:02 | 42 | 64 |
| Furthest level already touched Monday: yes | Tue 07:08 | 68 | 83 | Tue 08:36 | 62 | 82 |
| Furthest level already touched Monday: no | Wed 13:09 | 31 | 55 | Wed 12:26 | 31 | 55 |
| Monday: up > 0.10 range | Tue 22:26 | 47 | 72 | Wed 09:38 | 37 | 59 |
| Monday: up < 0.10 | Wed 06:10 | 43 | 67 | Wed 10:48 | 36 | 61 |
| Monday: down < 0.10 | Wed 08:14 | 44 | 63 | Wed 09:22 | 38 | 58 |
| Monday: down > 0.10 range | Wed 14:00 | 36 | 54 | Tue 14:08 | 52 | 74 |
| vs prior month: above high | Tue 20:32 | 48 | 75 | Tue 22:41 | 45 | 67 |
| vs prior month: upper half | Wed 08:08 | 44 | 65 | Wed 09:04 | 40 | 62 |
| vs prior month: lower half | Wed 08:52 | 38 | 67 | Wed 00:09 | 45 | 72 |
| vs prior month: below low | Wed 08:55 | 38 | 59 | Tue 21:34 | 43 | 71 |
| vs prior week: above high | Tue 12:34 | 53 | 74 | Wed 09:38 | 35 | 59 |
| vs prior week: upper half | Wed 08:55 | 42 | 61 | Wed 08:29 | 41 | 63 |
| vs prior week: lower half | Wed 08:32 | 42 | 65 | Wed 08:26 | 41 | 63 |
| vs prior week: below low | Wed 20:23 | 26 | 47 | Tue 10:34 | 60 | 82 |
| Open between: H4-H5 | Tue 08:22 | 65 | 90 | Tue 21:35 | 50 | 64 |
| Open between: H3-H4 | Wed 09:30 | 38 | 62 | Wed 21:14 | 24 | 50 |
| Open between: H2-H3 | Tue 11:06 | 54 | 67 | Wed 04:14 | 43 | 68 |
| Open between: H1-H2 | Wed 04:00 | 46 | 78 | Wed 11:19 | 39 | 56 |
| Open between: C-H1 | Wed 09:45 | 38 | 68 | Wed 09:31 | 37 | 63 |
| Open between: L1-C | Tue 22:21 | 48 | 61 | Wed 09:04 | 40 | 64 |
| Open between: L2-L1 | Wed 09:54 | 39 | 58 | Tue 11:37 | 55 | 78 |
| Open between: L3-L2 | Wed 12:40 | 39 | 55 | Tue 17:44 | 50 | 66 |
| Open between: L4-L3 | Thu 08:24 | 25 | 40 | Wed 08:14 | 44 | 66 |

### 1.15 Prior day's high / low: taken, swept back, overnight vs RTH, and how many times

`pdhl_sweeps.py`. The futures day (18:00-17:00 ET) against the prior futures day's high / low (PDH / PDL), same
days as 1.7. When it happens is split into **overnight** (18:00-09:30), **RTH** (09:30-16:00) and 16:00-17:00.

Definitions (PDH; PDL is the mirror image):

- **taken**: a bar traded above PDH (by at least a tick). The day opens above PDH on about 2% of days; those days
  are left out of the PDH numbers.
- **taken, closed back inside**: PDH was taken, but the day closed (17:00) back below it, i.e. the sweep didn't
  hold. **Closed beyond** = the day closed above PDH.
- **visit**: one trip above PDH. It starts at the first bar trading above PDH and ends at the first 1-minute close
  back below it (the same bar, if that bar closes back below).
  - A new visit counts only once price has traded back at least **0.25 x the prior day's range** below PDH, so
    chop around the level is one visit.
  - With a 0.05 reset the count mostly measures that chop: about 5 trips per day taken.
  - Counts at 0.10, 0.05 and 0 (every re-cross) are in `results/pdhl_summary.csv`.
- **Moves** are in prior-day ranges.

Splits by weekday and opening position, and 2023+: `results/pdhl_summary.csv`, `pdhl_sessions.csv`,
`pdhl_timing.csv`, `pdhl_episodes.csv`, `pdhl_summary.txt`.

**How often taken, and how the day closed (% of days)**

| | days | taken | taken, closed back inside | closed beyond | closed beyond, of days taken | both PDH and PDL taken | taken first, of those |
|---|---|---|---|---|---|---|---|
| NQ PDH | 3,826 | 56 | 26 | 31 | 54 | 13 | 59 |
| NQ PDL | 3,828 | 43 | 24 | 20 | 45 | 13 | 42 |
| ES PDH | 3,509 | 55 | 25 | 29 | 54 | 12 | 59 |
| ES PDL | 3,506 | 43 | 23 | 20 | 45 | 12 | 41 |
| GC PDH | 2,925 | 48 | 24 | 24 | 51 | 10 | 53 |
| GC PDL | 2,957 | 46 | 24 | 23 | 49 | 10 | 47 |

**Taken overnight vs in RTH (% of days)**

| | taken | overnight only | RTH only | both | only 16:00-17:00 | first taken overnight / in RTH (% of days taken) |
|---|---|---|---|---|---|---|
| NQ PDH | 56 | 5.3 | 18 | 32 | 1.1 | 67 / 31 |
| NQ PDL | 43 | 4.8 | 17 | 21 | 0.6 | 60 / 39 |
| ES PDH | 55 | 5.2 | 17 | 32 | 0.6 | 68 / 31 |
| ES PDL | 43 | 5.1 | 16 | 22 | 0.4 | 62 / 37 |
| GC PDH | 48 | 10 | 8.3 | 30 | 0.1 | 83 / 17 |
| GC PDL | 46 | 10 | 9.2 | 27 | 0.3 | 80 / 20 |

**RTH, given the overnight (%)**

| | taken overnight (% of days) | RTH trades beyond it, if taken overnight | RTH opens beyond it, if taken overnight | RTH takes it again, if taken overnight and RTH opens back inside (days) | RTH takes it, if not taken overnight |
|---|---|---|---|---|---|
| NQ PDH | 38 | 86 | 51 | 71 (711) | 28 |
| NQ PDL | 26 | 82 | 43 | 68 (563) | 23 |
| ES PDH | 37 | 86 | 51 | 71 (644) | 27 |
| ES PDL | 27 | 81 | 43 | 66 (533) | 22 |
| GC PDH | 40 | 75 | 52 | 47 (553) | 14 |
| GC PDL | 37 | 72 | 47 | 48 (583) | 15 |

**Visits: how many, and where (on days the level is taken)**

| | 1 visit | 2 | 3+ | mean | share of all visits starting in RTH | 2nd visit starts in RTH | closed beyond, if first taken overnight / in RTH |
|---|---|---|---|---|---|---|---|
| NQ PDH | 65 | 23 | 12 | 1.53 | 47 | 73 | 53 / 56 |
| NQ PDL | 59 | 26 | 15 | 1.63 | 54 | 74 | 43 / 49 |
| ES PDH | 64 | 24 | 12 | 1.54 | 45 | 69 | 52 / 57 |
| ES PDL | 56 | 27 | 17 | 1.72 | 53 | 71 | 44 / 47 |
| GC PDH | 65 | 24 | 10 | 1.50 | 28 | 44 | 51 / 50 |
| GC PDL | 63 | 25 | 12 | 1.55 | 31 | 43 | 48 / 51 |

**When: first time taken, and start of the second visit (% of those events)**

| | events | median | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 | by 03:00 | by 09:30 | by 12:00 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| NQ PDH first taken | 2,154 | 04:24 | 42 | 17 | 7.9 | 22 | 9.4 | 1.9 | 42 | 67 | 89 |
| NQ PDH 2nd visit | 753 | 10:36 | 2.8 | 10 | 10 | 44 | 30 | 4.2 | 2.8 | 23 | 66 |
| NQ PDL first taken | 1,656 | 06:50 | 36 | 17 | 6.6 | 26 | 13 | 1.5 | 36 | 60 | 86 |
| NQ PDL 2nd visit | 680 | 10:25 | 4.9 | 11 | 7.5 | 46 | 28 | 2.4 | 4.9 | 23 | 70 |
| ES PDH first taken | 1,927 | 04:35 | 42 | 18 | 8.2 | 19 | 12 | 1.1 | 42 | 68 | 87 |
| ES PDH 2nd visit | 684 | 10:44 | 4.4 | 13 | 9.2 | 39 | 31 | 3.8 | 4.4 | 27 | 66 |
| ES PDL first taken | 1,504 | 06:12 | 37 | 18 | 7.2 | 23 | 14 | 0.9 | 37 | 62 | 85 |
| ES PDL 2nd visit | 657 | 10:40 | 5.6 | 14 | 7.0 | 38 | 33 | 2.3 | 5.6 | 27 | 65 |
| GC PDH first taken | 1,403 | 02:30 | 53 | 17 | 13 | 12 | 5.1 | 0.1 | 53 | 83 | 95 |
| GC PDH 2nd visit | 489 | 09:05 | 12 | 20 | 23 | 28 | 16 | 1.2 | 12 | 55 | 83 |
| GC PDL first taken | 1,373 | 03:30 | 47 | 19 | 13 | 14 | 5.5 | 0.6 | 47 | 80 | 94 |
| GC PDL 2nd visit | 508 | 09:00 | 13 | 22 | 20 | 27 | 16 | 1.4 | 13 | 55 | 82 |

**Each visit beyond the level, by where it starts: how long until a 1-minute close back inside, how far it went**

| | starts | visits | back inside within 5 min | within 30 min | still beyond at 17:00 | minutes to close back: median / p75 | furthest beyond, prior-day ranges: median / p75 |
|---|---|---|---|---|---|---|---|
| NQ PDH | overnight | 1,631 | 58 | 76 | 3.3 | 3 / 21 | 0.034 / 0.100 |
| NQ PDH | RTH | 1,565 | 72 | 87 | 6.3 | 2 / 5 | 0.030 / 0.092 |
| NQ PDH | 16-17 | 102 | 62 | 75 | 25 | 2 / 3 | 0.050 / 0.128 |
| NQ PDL | overnight | 1,173 | 62 | 80 | 3.3 | 2 / 13 | 0.036 / 0.112 |
| NQ PDL | RTH | 1,464 | 73 | 88 | 5.5 | 2 / 4 | 0.041 / 0.127 |
| NQ PDL | 16-17 | 62 | 76 | 82 | 18 | 1 / 2 | 0.035 / 0.173 |
| ES PDH | overnight | 1,546 | 53 | 74 | 4.3 | 4 / 26 | 0.043 / 0.124 |
| ES PDH | RTH | 1,343 | 66 | 82 | 8.0 | 2 / 7 | 0.045 / 0.120 |
| ES PDH | 16-17 | 73 | 86 | 88 | 12 | 2 / 2 | 0.029 / 0.060 |
| ES PDL | overnight | 1,161 | 61 | 79 | 2.1 | 3 / 16 | 0.050 / 0.118 |
| ES PDL | RTH | 1,381 | 69 | 85 | 6.5 | 2 / 6 | 0.051 / 0.152 |
| ES PDL | 16-17 | 44 | 80 | 82 | 18 | 1 / 2 | 0.026 / 0.067 |
| GC PDH | overnight | 1,498 | 65 | 80 | 5.4 | 2 / 9 | 0.050 / 0.138 |
| GC PDH | RTH | 595 | 70 | 85 | 9.4 | 2 / 5 | 0.046 / 0.136 |
| GC PDL | overnight | 1,460 | 67 | 82 | 4.9 | 2 / 9 | 0.059 / 0.167 |
| GC PDL | RTH | 657 | 74 | 86 | 8.4 | 2 / 4 | 0.047 / 0.141 |

### 1.16 Prior week's high / low: taken, when, how many times, and how the week closed

`pwhl_sweeps.py`. The weekly version of 1.15: the futures week (Sunday 18:00 - Friday 17:00 ET) against the prior
futures week's high / low (PWH / PWL). Same definitions of taken, closed beyond and visit; the visit reset is 0.25 x the
prior **week's** range, and moves are in prior-week ranges. Weeks that open beyond the level (1-4%) are left out of that
side. Roll weeks and the week after them are dropped. 2023+ and splits by where the week opened: `results/pwhl_*.csv`.

**How often taken, and how the week closed (% of weeks)**

|  | weeks | taken | taken, closed back inside | closed beyond | closed beyond, of weeks taken | both PWH and PWL taken | taken first, of those |
|---|---|---|---|---|---|---|---|
| NQ PWH | 704 | 62 | 25 | 37 | 60 | 11 | 58 |
| NQ PWL | 707 | 40 | 22 | 18 | 45 | 11 | 42 |
| ES PWH | 636 | 63 | 25 | 38 | 60 | 12 | 62 |
| ES PWL | 638 | 38 | 21 | 17 | 44 | 12 | 38 |
| GC PWH | 545 | 50 | 23 | 28 | 55 | 9.4 | 57 |
| GC PWL | 558 | 45 | 22 | 23 | 51 | 9.1 | 43 |

**Weekday it is first taken (% of weeks taken) / if not taken by that day's close, % taken later in the week**

|  | Mon | Tue | Wed | Thu | Fri |
|---|---|---|---|---|---|
| NQ PWH | 55 / 42 | 18 / 30 | 12 / 19 | 7.8 / 10 | 6.9 / - |
| NQ PWL | 46 / 26 | 18 / 19 | 15 / 12 | 9.3 / 7.2 | 12 / - |
| ES PWH | 50 / 46 | 20 / 34 | 14 / 21 | 10 / 8.9 | 5.8 / - |
| ES PWL | 41 / 27 | 20 / 20 | 17 / 12 | 13 / 5.5 | 9.5 / - |
| GC PWH | 47 / 35 | 18 / 26 | 15 / 17 | 11 / 8.8 | 9.4 / - |
| GC PWL | 45 / 31 | 25 / 20 | 14 / 12 | 8.8 / 6.1 | 8.0 / - |

**Time of day it is first taken (% of weeks taken)**

|  | weeks taken | 18-03 Asia | 03-08 London | 08-09:30 | 09:30-12 | 12-16 | 16-17 | overnight | RTH |
|---|---|---|---|---|---|---|---|---|---|
| NQ PWH | 434 | 33 | 12 | 6.2 | 29 | 16 | 3.0 | 52 | 45 |
| NQ PWL | 280 | 29 | 14 | 3.2 | 33 | 20 | 1.4 | 46 | 53 |
| ES PWH | 400 | 31 | 14 | 7.2 | 26 | 20 | 2.0 | 52 | 46 |
| ES PWL | 243 | 22 | 18 | 6.2 | 31 | 21 | 1.7 | 46 | 52 |
| GC PWH | 275 | 44 | 11 | 12 | 23 | 10 | 0.0 | 67 | 33 |
| GC PWL | 251 | 34 | 18 | 20 | 19 | 7.6 | 1.2 | 72 | 27 |

**After it is first taken (%)**

|  | that day closes beyond | week closes beyond, if that day closed beyond | week closes beyond, if that day closed back inside | level trades again the next day | 1 / 2 / 3+ visits |
|---|---|---|---|---|---|
| NQ PWH | 58 | 71 | 45 | 57 | 66 / 24 / 10 |
| NQ PWL | 46 | 56 | 33 | 59 | 59 / 27 / 14 |
| ES PWH | 51 | 74 | 45 | 59 | 66 / 23 / 12 |
| ES PWL | 46 | 56 | 33 | 62 | 57 / 28 / 14 |
| GC PWH | 58 | 68 | 34 | 54 | 71 / 18 / 12 |
| GC PWL | 51 | 58 | 43 | 59 | 62 / 27 / 10 |

The two "week closes beyond" columns leave out weeks first taken on the last day.

**Each visit, by where it starts**

|  | starts | visits | back inside within 5 min | within 30 min | still beyond at the week's close | furthest beyond, prior-week ranges: median / p75 |
|---|---|---|---|---|---|---|
| NQ PWH | overnight | 286 | 65 | 79 | 2.1 | 0.011 / 0.033 |
| NQ PWH | RTH | 336 | 70 | 84 | 3.3 | 0.014 / 0.035 |
| NQ PWL | overnight | 169 | 67 | 83 | 2.4 | 0.020 / 0.044 |
| NQ PWL | RTH | 275 | 73 | 86 | 2.9 | 0.021 / 0.063 |
| ES PWH | overnight | 270 | 59 | 76 | 2.2 | 0.017 / 0.050 |
| ES PWH | RTH | 313 | 66 | 78 | 5.4 | 0.019 / 0.050 |
| ES PWL | overnight | 164 | 63 | 76 | 3.7 | 0.022 / 0.084 |
| ES PWL | RTH | 225 | 66 | 86 | 1.8 | 0.030 / 0.086 |
| GC PWH | overnight | 247 | 62 | 77 | 4.5 | 0.027 / 0.111 |
| GC PWH | RTH | 144 | 54 | 74 | 8.3 | 0.034 / 0.108 |
| GC PWL | overnight | 265 | 68 | 78 | 4.9 | 0.031 / 0.124 |
| GC PWL | RTH | 111 | 71 | 86 | 1.8 | 0.032 / 0.085 |

### 1.17 Playbook: if this, then that, for every level

`levels_playbook.py`; every table for every level, market and 2023+ is in `results/play_*.csv`, and `page/` holds the
interactive version (`page/build_data.py` makes its data).

- **hit**: the window trades **at** the level (its low <= level <= its high). A session that opens beyond the level and
  stays there has not hit it. This is why "RTH hits it again" here (69% for NQ PDH) is lower than "RTH trades beyond it, if
  taken overnight" in 1.15 (86%): that column also counts days RTH opened beyond PDH and never came back to it.
- Overnight = 18:00-09:30, RTH = 09:30-16:00. PWH / PWL use only days with no contract roll since the prior week began.
- **through / back**: after the first RTH hit, further in the direction price was travelling / back where it came from,
  measured from the level on later bars up to 16:00, in prior-day ranges.

**NQ: likelihood, and RTH given the overnight (% of days)**

| level | days | hit overnight | hit in RTH | hit in the whole day | RTH, if hit overnight | RTH, if not hit overnight | median first RTH hit | of RTH hits: by 10:00 / 12:00 |
|---|---|---|---|---|---|---|---|---|
| PDH | 3,906 | 39 | 44 | 57 | 69 (1,513) | 28 (2,393) | 09:53 | 54 / 82 |
| PDL | 3,906 | 27 | 35 | 44 | 67 (1,059) | 23 (2,847) | 10:02 | 48 / 79 |
| PWH | 3,465 | 17 | 23 | 28 | 73 (586) | 13 (2,879) | 10:01 | 48 / 78 |
| PWL | 3,465 | 11 | 16 | 19 | 71 (364) | 9.4 (3,101) | 10:11 | 42 / 75 |
| PP | 3,906 | 57 | 56 | 75 | 69 (2,233) | 40 (1,673) | 09:54 | 53 / 85 |
| R1 | 3,906 | 22 | 39 | 47 | 70 (849) | 30 (3,057) | 10:06 | 46 / 77 |
| S1 | 3,906 | 20 | 35 | 42 | 67 (780) | 26 (3,126) | 10:16 | 40 / 75 |
| R2 | 3,906 | 3.8 | 15 | 17 | 72 (150) | 13 (3,756) | 11:00 | 28 / 65 |
| S2 | 3,906 | 5.5 | 16 | 18 | 72 (215) | 13 (3,691) | 10:46 | 31 / 68 |
| H3 | 3,906 | 45 | 53 | 68 | 69 (1,766) | 40 (2,140) | 09:51 | 55 / 84 |
| H4 | 3,906 | 16 | 34 | 39 | 73 (610) | 27 (3,296) | 10:12 | 42 / 75 |
| L3 | 3,906 | 41 | 51 | 64 | 69 (1,585) | 39 (2,321) | 10:00 | 49 / 81 |
| L4 | 3,906 | 16 | 33 | 39 | 68 (639) | 26 (3,267) | 10:20 | 39 / 75 |

**ES: likelihood, and RTH given the overnight (% of days)**

| level | days | hit overnight | hit in RTH | hit in the whole day | RTH, if hit overnight | RTH, if not hit overnight | median first RTH hit | of RTH hits: by 10:00 / 12:00 |
|---|---|---|---|---|---|---|---|---|
| PDH | 3,585 | 39 | 43 | 56 | 68 (1,408) | 27 (2,177) | 10:02 | 48 / 77 |
| PDL | 3,585 | 28 | 34 | 44 | 65 (1,020) | 22 (2,565) | 10:18 | 39 / 75 |
| PWH | 3,175 | 19 | 24 | 31 | 68 (616) | 14 (2,559) | 10:12 | 42 / 74 |
| PWL | 3,175 | 11 | 16 | 19 | 70 (352) | 8.9 (2,823) | 10:18 | 40 / 75 |
| PP | 3,585 | 61 | 55 | 76 | 67 (2,171) | 38 (1,414) | 10:01 | 48 / 81 |
| R1 | 3,585 | 23 | 38 | 46 | 69 (839) | 29 (2,746) | 10:14 | 42 / 73 |
| S1 | 3,585 | 22 | 35 | 42 | 68 (781) | 25 (2,804) | 10:32 | 36 / 71 |
| R2 | 3,585 | 4.5 | 14 | 16 | 67 (163) | 12 (3,422) | 11:11 | 26 / 58 |
| S2 | 3,585 | 6.2 | 17 | 19 | 72 (221) | 13 (3,364) | 11:01 | 31 / 61 |
| H3 | 3,585 | 47 | 51 | 67 | 68 (1,686) | 37 (1,899) | 10:00 | 49 / 80 |
| H4 | 3,585 | 17 | 33 | 40 | 68 (616) | 26 (2,969) | 10:28 | 38 / 69 |
| L3 | 3,585 | 45 | 49 | 65 | 67 (1,602) | 35 (1,983) | 10:10 | 42 / 77 |
| L4 | 3,585 | 19 | 33 | 40 | 66 (687) | 25 (2,898) | 10:30 | 35 / 71 |

**GC: likelihood, and RTH given the overnight (% of days)**

| level | days | hit overnight | hit in RTH | hit in the whole day | RTH, if hit overnight | RTH, if not hit overnight | median first RTH hit | of RTH hits: by 10:00 / 12:00 |
|---|---|---|---|---|---|---|---|---|
| PDH | 2,977 | 41 | 27 | 49 | 48 (1,207) | 14 (1,770) | 10:04 | 45 / 80 |
| PDL | 2,977 | 37 | 26 | 47 | 47 (1,115) | 14 (1,862) | 10:09 | 41 / 82 |
| PWH | 2,679 | 18 | 14 | 24 | 49 (485) | 6.6 (2,194) | 10:14 | 41 / 79 |
| PWL | 2,679 | 17 | 13 | 22 | 48 (452) | 5.3 (2,227) | 10:04 | 45 / 82 |
| PP | 2,977 | 71 | 42 | 77 | 51 (2,107) | 22 (870) | 10:00 | 49 / 83 |
| R1 | 2,977 | 32 | 27 | 42 | 52 (945) | 15 (2,032) | 10:03 | 44 / 81 |
| S1 | 2,977 | 31 | 26 | 42 | 49 (933) | 15 (2,044) | 10:13 | 38 / 80 |
| R2 | 2,977 | 12 | 13 | 18 | 54 (343) | 7.6 (2,634) | 10:13 | 39 / 77 |
| S2 | 2,977 | 11 | 12 | 18 | 51 (332) | 7.1 (2,645) | 10:20 | 39 / 78 |
| H3 | 2,977 | 56 | 38 | 65 | 52 (1,653) | 21 (1,324) | 10:01 | 47 / 82 |
| H4 | 2,977 | 27 | 25 | 38 | 52 (800) | 15 (2,177) | 10:06 | 41 / 80 |
| L3 | 2,977 | 54 | 36 | 64 | 49 (1,621) | 20 (1,356) | 10:05 | 46 / 82 |
| L4 | 2,977 | 28 | 24 | 38 | 50 (830) | 14 (2,147) | 10:14 | 38 / 79 |

**RTH hit rate by distance from the 09:30 open, prior-day ranges (%, days in brackets)**

|  | level | 0-0.1 | 0.1-0.25 | 0.25-0.5 | 0.5-1 | 1+ |
|---|---|---|---|---|---|---|
| NQ | PDH | 92 (588) | 66 (729) | 46 (940) | 20 (1,164) | 8.0 (485) |
| NQ | PDL | 92 (297) | 76 (453) | 49 (681) | 20 (1,656) | 10 (819) |
| NQ | PWH | 89 (218) | 67 (313) | 45 (502) | 17 (869) | 2.6 (1,563) |
| NQ | PWL | 93 (139) | 72 (186) | 42 (294) | 21 (526) | 2.5 (2,320) |
| ES | PDH | 93 (492) | 68 (707) | 45 (853) | 19 (1,059) | 6.5 (474) |
| ES | PDL | 94 (269) | 76 (376) | 49 (653) | 19 (1,508) | 11 (779) |
| ES | PWH | 90 (210) | 71 (309) | 43 (467) | 15 (863) | 2.6 (1,326) |
| ES | PWL | 93 (126) | 69 (174) | 49 (256) | 19 (513) | 1.7 (2,106) |
| GC | PDH | 90 (273) | 57 (389) | 34 (663) | 10 (1,061) | 3.9 (591) |
| GC | PDL | 86 (222) | 58 (378) | 37 (656) | 11 (1,012) | 3.4 (709) |
| GC | PWH | 88 (113) | 58 (168) | 34 (319) | 10 (572) | 1.2 (1,507) |
| GC | PWL | 85 (96) | 60 (176) | 28 (268) | 10 (562) | 1.2 (1,577) |

**Not hit in RTH by a given time: % hit later, before 16:00**

|  | level | 10:00 | 10:30 | 12:00 | 14:00 | 15:00 |
|---|---|---|---|---|---|---|
| NQ | PDH | 27 | 21 | 12 | 6.2 | 2.8 |
| NQ | PDL | 22 | 17 | 10 | 5.5 | 2.6 |
| NQ | PWH | 14 | 11 | 6.4 | 2.9 | 1.3 |
| NQ | PWL | 10 | 7.6 | 4.5 | 2.3 | 1.3 |
| ES | PDH | 29 | 23 | 15 | 8.8 | 5.3 |
| ES | PDL | 24 | 19 | 11 | 5.8 | 2.8 |
| ES | PWH | 16 | 13 | 7.8 | 4.6 | 2.7 |
| ES | PWL | 10 | 7.8 | 4.5 | 2.4 | 1.1 |
| GC | PDH | 17 | 12 | 7.1 | 3.7 | 1.0 |
| GC | PDL | 18 | 13 | 6.2 | 2.9 | 0.9 |
| GC | PWH | 9.0 | 7.0 | 3.4 | 1.8 | 0.6 |
| GC | PWL | 7.4 | 5.3 | 2.5 | 1.6 | 0.5 |

**After the first RTH hit (%)**

|  | level | RTH opened | days | 0.25 through first | 0.25 back first | neither | RTH closes through |
|---|---|---|---|---|---|---|---|
| NQ | PDH | below it | 1198 | 39 | 41 | 20 | 55 |
| NQ | PDH | above it | 521 | 53 | 37 | 10 | 50 |
| NQ | PDL | below it | 319 | 53 | 41 | 5.6 | 57 |
| NQ | PDL | above it | 1046 | 48 | 44 | 8.4 | 48 |
| NQ | PWH | below it | 501 | 39 | 41 | 20 | 56 |
| NQ | PWH | above it | 311 | 45 | 48 | 7.1 | 46 |
| NQ | PWL | below it | 192 | 42 | 39 | 19 | 51 |
| NQ | PWL | above it | 359 | 47 | 38 | 15 | 48 |
| ES | PDH | below it | 1060 | 41 | 38 | 22 | 53 |
| ES | PDH | above it | 492 | 51 | 37 | 12 | 47 |
| ES | PDL | below it | 290 | 54 | 40 | 5.9 | 56 |
| ES | PDL | above it | 933 | 48 | 45 | 6.6 | 46 |
| ES | PWH | below it | 481 | 41 | 36 | 23 | 57 |
| ES | PWH | above it | 295 | 45 | 44 | 12 | 46 |
| ES | PWL | below it | 196 | 45 | 38 | 16 | 51 |
| ES | PWL | above it | 300 | 52 | 40 | 7.7 | 52 |
| GC | PDH | below it | 508 | 41 | 36 | 23 | 48 |
| GC | PDH | above it | 310 | 45 | 32 | 24 | 46 |
| GC | PDL | below it | 232 | 43 | 36 | 21 | 49 |
| GC | PDL | above it | 556 | 40 | 40 | 20 | 51 |
| GC | PWH | below it | 217 | 43 | 34 | 23 | 49 |
| GC | PWH | above it | 165 | 35 | 40 | 25 | 44 |
| GC | PWL | below it | 142 | 42 | 37 | 21 | 51 |
| GC | PWL | above it | 195 | 45 | 32 | 24 | 56 |

### 1.18 Overnight range size, and which pivots RTH reaches

`overnight_range.py`. Overnight range (18:00-09:30) against the median of the previous 20 usable days: small < 0.75x,
normal 0.75-1.25x, big 1.25-1.75x, very big > 1.75x. Up / down = the 09:30 open above / below the 18:00 open. A hit means
RTH trades at the level; a session that opens past a pivot and never returns has not hit it. Camarilla levels, 2023+,
"any direction" rows and the highest / lowest pivot for every level: `results/onr_hits.csv`, `onr_groups.csv`.

`cards/make_cards.js` draws the share cards in `cards/<symbol>/` from these files and those of 1.16-1.17.

**NQ, floor pivots: % of days RTH hits each level, the most common highest / lowest pivot hit, and the overnight high / low**

| overnight | days | S3 | S2 | S1 | PP | R1 | R2 | R3 | highest pivot hit | lowest pivot hit | RTH above ON high | RTH below ON low |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small, up | 600 | 2.0 | 6.0 | 22 | 56 | 52 | 19 | 4.7 | R1 (34) | PP (35) | 79 | 60 |
| normal, up | 966 | 2.5 | 8.2 | 21 | 52 | 57 | 24 | 7.3 | R1 (37) | PP (34) | 77 | 46 |
| big, up | 392 | 2.8 | 7.9 | 20 | 53 | 56 | 26 | 7.6 | R1 (38) | PP (35) | 74 | 40 |
| very big, up | 228 | 1.8 | 5.7 | 14 | 47 | 51 | 32 | 11 | R1 (33) | PP (36) | 77 | 24 |
| small, down | 384 | 6.0 | 13 | 43 | 76 | 24 | 5.7 | 1.0 | PP (57) | PP (43) | 65 | 78 |
| normal, down | 706 | 13 | 26 | 54 | 65 | 20 | 4.2 | 0.7 | PP (49) | PP (33) | 51 | 74 |
| big, down | 354 | 15 | 33 | 60 | 54 | 16 | 5.1 | 1.1 | PP (39) | S1 (35) | 36 | 73 |
| very big, down | 239 | 27 | 48 | 59 | 40 | 7.5 | 2.1 | 0.4 | PP (33) | S1 (32) | 30 | 71 |

**ES, floor pivots: % of days RTH hits each level, the most common highest / lowest pivot hit, and the overnight high / low**

| overnight | days | S3 | S2 | S1 | PP | R1 | R2 | R3 | highest pivot hit | lowest pivot hit | RTH above ON high | RTH below ON low |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small, up | 517 | 2.5 | 6.0 | 20 | 53 | 51 | 15 | 3.5 | R1 (37) | PP (35) | 77 | 52 |
| normal, up | 894 | 3.1 | 7.3 | 20 | 53 | 60 | 23 | 6.3 | R1 (42) | PP (35) | 73 | 44 |
| big, up | 339 | 2.6 | 6.5 | 18 | 52 | 58 | 27 | 10 | R1 (40) | PP (35) | 77 | 33 |
| very big, up | 201 | 1.5 | 5.5 | 15 | 44 | 54 | 28 | 13 | R1 (39) | PP (34) | 81 | 23 |
| small, down | 388 | 5.1 | 17 | 42 | 71 | 26 | 8.5 | 2.1 | PP (51) | PP (42) | 56 | 74 |
| normal, down | 643 | 12 | 27 | 56 | 64 | 17 | 4.7 | 0.3 | PP (50) | S1 (32) | 44 | 72 |
| big, down | 293 | 13 | 33 | 62 | 52 | 11 | 1.7 | 0.3 | PP (42) | S1 (38) | 37 | 69 |
| very big, down | 254 | 28 | 46 | 56 | 36 | 7.5 | 3.1 | 0.8 | S1 (35) | S1 (28) | 26 | 67 |

**GC, floor pivots: % of days RTH hits each level, the most common highest / lowest pivot hit, and the overnight high / low**

| overnight | days | S3 | S2 | S1 | PP | R1 | R2 | R3 | highest pivot hit | lowest pivot hit | RTH above ON high | RTH below ON low |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| small, up | 368 | 1.1 | 3.8 | 12 | 56 | 35 | 11 | 3.0 | PP (43) | PP (45) | 61 | 38 |
| normal, up | 723 | 0.3 | 1.8 | 7.3 | 44 | 50 | 19 | 6.6 | R1 (38) | PP (37) | 61 | 19 |
| big, up | 320 | 0.0 | 1.6 | 7.8 | 29 | 46 | 39 | 21 | R1 (27) | R1 (33) | 58 | 12 |
| very big, up | 130 | 0.0 | 2.3 | 5.4 | 22 | 35 | 35 | 32 | R3 (28) | R1 (23) | 57 | 12 |
| small, down | 316 | 3.5 | 10 | 40 | 61 | 13 | 3.2 | 1.9 | PP (51) | PP (41) | 38 | 61 |
| normal, down | 649 | 8.5 | 22 | 49 | 48 | 7.9 | 3.1 | 0.8 | PP (42) | S1 (34) | 19 | 59 |
| big, down | 277 | 20 | 36 | 50 | 26 | 7.6 | 2.9 | 1.1 | S1 (37) | S1 (33) | 12 | 53 |
| very big, down | 163 | 27 | 30 | 26 | 15 | 2.5 | 0.0 | 0.0 | S2 (20) | S3 (23) | 1.8 | 58 |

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

### The indicator's tables, regenerated (`indicator_tables.py`)

`python3 research/pivots/indicator_tables.py "<path to Daily Floor Pivots.txt>"` recomputes every number in the
indicator's two tables for NQ, ES and GC with the corrected day handling above (results in
`results/indicator_tables.json`) and rewrites the tables, which then pick the numbers for the chart's symbol. Zones
follow the indicator's own rules. The "continue / reject", "1st → continue" and "multi-touch" rows are dropped
(they measure the rest of the day's range). First touches in RTH happen early: the median is 4-24 minutes after
09:30 for every level, not the 1-3 hours the notebook's averages showed.

### The Volatility Adjusted Pivots study (`research/volatility/vol_signals/pivots_study.py`)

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
