# RTH level hits and what happens next

`python3 research/stats/level_hits.py`. NQ 1-minute, about 4,000 days, June 2010 to 9 Dec 2026. Definitions are in the script's docstring.
Baseline = a level at the same distance (in average daily ranges) placed on 10 random other days of the same year.

## 1. Hit during RTH

IB levels count from 10:30, NY AM levels from 12:00, the rest from 09:30.

| Level | Hit | Baseline | Open above both Asia and London | Open inside London | Open below both |
|---|---|---|---|---|---|
| PDH | 44% | 45% | 54% | 44% | 26% |
| PDL | 35% | 35% | 21% | 35% | 53% |
| PWH | 24% | 26% | 27% | 23% | 18% |
| PWL | 16% | 14% | 12% | 17% | 19% |
| PD GP 0.5 | 50% | 49% | 43% | 51% | 49% |
| PD GP 50% | 51% | 50% | 46% | 52% | 49% |
| PD GP 0.618 | 52% | 50% | 48% | 53% | 48% |
| PW GP 0.5 | 24% | 24% | 24% | 24% | 27% |
| PW GP 50% | 25% | 25% | 26% | 25% | 25% |
| PW GP 0.618 | 26% | 26% | 26% | 25% | 27% |
| Asia H | 67% | 64% | 64% | 71% | 43% |
| Asia L | 63% | 61% | 40% | 67% | 67% |
| London H | 70% | 68% | 81% | 73% | 42% |
| London L | 66% | 65% | 43% | 69% | 84% |
| Midnight Open | 69% | 66% | 53% | 74% | 56% |
| IB H | 63% | 61% | 60% | 64% | 65% |
| IB L | 55% | 55% | 56% | 55% | 55% |
| IB 50% | 72% | 72% | 68% | 73% | 72% |
| NY AM H | 46% | 47% | 47% | 47% | 40% |
| NY AM L | 37% | 37% | 36% | 37% | 39% |

## 2. After the first hit

Break = goes 0.2 x ADR beyond the level before 0.2 x ADR back. Beyond / back = median furthest move each way by 16:00, % of the prior day's range.

| Level, side price came from | Hits | 5-min close rejects | Breaks first (baseline) | RTH closes beyond (baseline) | Beyond | Back |
|---|---|---|---|---|---|---|
| PDH, from above | 509 | 51% | 60% (49%) | 50% (46%) | 35% | 26% |
| PDH, from below | 1193 | 54% | 50% (51%) | 55% (56%) | 24% | 26% |
| PDL, from above | 1039 | 47% | 51% (51%) | 48% (47%) | 33% | 33% |
| PDL, from below | 318 | 49% | 55% (52%) | 57% (56%) | 38% | 30% |
| PWH, from above | 309 | 55% | 49% (51%) | 46% (46%) | 35% | 33% |
| PWH, from below | 505 | 56% | 50% (52%) | 56% (54%) | 25% | 25% |
| PWL, from above | 355 | 51% | 52% (53%) | 47% (48%) | 28% | 25% |
| PWL, from below | 191 | 55% | 47% (50%) | 51% (55%) | 24% | 25% |
| PD GP 0.5, from above | 1094 | 51% | 50% (51%) | 45% (47%) | 32% | 30% |
| PD GP 0.5, from below | 849 | 52% | 50% (52%) | 56% (56%) | 31% | 29% |
| PD GP 50%, from above | 1077 | 51% | 51% (50%) | 45% (47%) | 31% | 30% |
| PD GP 50%, from below | 917 | 49% | 52% (52%) | 55% (56%) | 28% | 30% |
| PD GP 0.618, from above | 1073 | 51% | 52% (51%) | 46% (47%) | 31% | 29% |
| PD GP 0.618, from below | 957 | 52% | 52% (51%) | 56% (56%) | 28% | 28% |
| PW GP 0.5, from above | 445 | 55% | 49% (50%) | 46% (46%) | 32% | 31% |
| PW GP 0.5, from below | 398 | 51% | 54% (52%) | 57% (57%) | 27% | 23% |
| PW GP 50%, from above | 449 | 51% | 52% (50%) | 46% (46%) | 34% | 31% |
| PW GP 50%, from below | 410 | 46% | 53% (51%) | 54% (57%) | 24% | 22% |
| PW GP 0.618, from above | 471 | 51% | 54% (51%) | 44% (46%) | 33% | 31% |
| PW GP 0.618, from below | 414 | 54% | 52% (52%) | 54% (57%) | 22% | 23% |
| Asia H, from above | 1031 | 54% | 52% (50%) | 47% (47%) | 33% | 28% |
| Asia H, from below | 1626 | 53% | 46% (52%) | 52% (56%) | 24% | 28% |
| Asia L, from above | 1713 | 52% | 50% (51%) | 47% (47%) | 30% | 30% |
| Asia L, from below | 792 | 50% | 53% (51%) | 57% (55%) | 32% | 28% |
| London H, from above | 642 | 54% | 52% (50%) | 50% (47%) | 37% | 27% |
| London H, from below | 2161 | 51% | 48% (51%) | 54% (56%) | 26% | 28% |
| London L, from above | 2147 | 52% | 51% (50%) | 45% (47%) | 30% | 30% |
| London L, from below | 504 | 49% | 53% (51%) | 55% (55%) | 32% | 31% |
| Midnight Open, from above | 1443 | 52% | 53% (50%) | 46% (47%) | 32% | 28% |
| Midnight Open, from below | 1289 | 55% | 47% (51%) | 53% (56%) | 27% | 29% |
| IB H, from below | 2528 | 51% | 53% (52%) | 55% (55%) | 21% | 18% |
| IB L, from above | 2217 | 48% | 53% (52%) | 48% (47%) | 26% | 23% |
| IB 50%, from above | 1526 | 53% | 53% (52%) | 47% (47%) | 25% | 23% |
| IB 50%, from below | 1349 | 49% | 52% (52%) | 58% (55%) | 25% | 21% |
| NY AM H, from below | 1848 | 51% | 52% (51%) | 55% (54%) | 15% | 13% |
| NY AM L, from above | 1482 | 50% | 54% (52%) | 49% (47%) | 21% | 19% |

## 3. After the 5-minute close

| Level | After a reject: closes beyond | After an accept: closes beyond | Reject: next level out first | Accept: next level out first |
|---|---|---|---|---|
| PDH | 50% | 58% | 35% | 66% |
| PDL | 44% | 55% | 31% | 62% |
| PWH | 48% | 57% | 28% | 69% |
| PWL | 44% | 53% | 30% | 63% |
| PD GP 0.5 | 46% | 55% | 29% | 62% |
| PD GP 50% | 45% | 54% | 23% | 70% |
| PD GP 0.618 | 44% | 57% | 29% | 68% |
| PW GP 0.5 | 46% | 58% | 28% | 63% |
| PW GP 50% | 46% | 53% | 30% | 74% |
| PW GP 0.618 | 42% | 56% | 33% | 69% |
| Asia H | 47% | 54% | 31% | 69% |
| Asia L | 47% | 55% | 29% | 68% |
| London H | 48% | 58% | 29% | 65% |
| London L | 42% | 53% | 29% | 62% |
| Midnight Open | 45% | 54% | 30% | 73% |
| IB H | 50% | 60% | 35% | 64% |
| IB L | 44% | 52% | 31% | 63% |
| IB 50% | 47% | 58% | 36% | 70% |
| NY AM H | 48% | 62% | 30% | 58% |
| NY AM L | 44% | 53% | 27% | 61% |

## 4. Also hit later the same RTH

Row = the level just hit, column = % of those days the other level then trades before 16:00. All levels: `next_hit.csv`, baseline in `next_hit_baseline.csv`.

| Hit | PDH | PDL | PWH | PWL | PD GP 50% | Asia H | Asia L | London H | London L | Midnight Open |
|---|---|---|---|---|---|---|---|---|---|---|
| PDH |  | 11% | 30% | 6% | 35% | 64% | 47% | 62% | 45% | 57% |
| PDL | 8% |  | 11% | 23% | 30% | 40% | 58% | 38% | 57% | 50% |
| PWH | 49% | 22% |  | 1% | 40% | 50% | 46% | 50% | 45% | 49% |
| PWL | 14% | 44% | 0% |  | 34% | 39% | 43% | 42% | 44% | 43% |
| PD GP 50% | 32% | 28% | 20% | 14% |  | 56% | 58% | 53% | 55% | 59% |
| Asia H | 49% | 26% | 22% | 12% | 51% |  | 56% | 76% | 56% | 77% |
| Asia L | 34% | 41% | 19% | 15% | 52% | 58% |  | 54% | 76% | 77% |
| London H | 48% | 23% | 24% | 12% | 46% | 74% | 48% |  | 44% | 65% |
| London L | 31% | 41% | 19% | 16% | 49% | 54% | 76% | 46% |  | 70% |
| Midnight Open | 42% | 34% | 21% | 14% | 52% | 77% | 75% | 68% | 69% |  |
| IB H | 35% | 15% | 18% | 8% | 32% | 47% | 32% | 55% | 28% | 42% |
| IB L | 22% | 35% | 14% | 14% | 36% | 37% | 51% | 31% | 58% | 46% |
| IB 50% | 34% | 27% | 18% | 12% | 41% | 54% | 53% | 56% | 56% | 57% |
| NY AM H | 27% | 8% | 14% | 6% | 22% | 32% | 18% | 40% | 12% | 26% |
| NY AM L | 13% | 29% | 10% | 12% | 26% | 23% | 37% | 16% | 44% | 30% |

## 5. Previous day / week high and low: hits and closes

`python3 research/stats/prior_hl_closes.py`. Close = RTH 16:00, full day 17:00, full week Friday. Hit = traded at the level inside that window.

| Window | Level | Hit | If hit: closes above | If hit: closes below | All: closes above | All: closes below | n |
|---|---|---|---|---|---|---|---|
| RTH | PDH | 44% | 54% | 46% | 31% | 69% | 3893 |
| RTH | PDL | 35% | 53% | 47% | 80% | 20% | 3893 |
| full day | PDH | 57% | 54% | 45% | 31% | 68% | 3893 |
| full day | PDL | 44% | 55% | 45% | 80% | 20% | 3893 |
| RTH | PWH | 24% | 56% | 43% | 30% | 69% | 3452 |
| RTH | PWL | 16% | 52% | 48% | 86% | 14% | 3452 |
| full day | PWH | 29% | 57% | 43% | 31% | 69% | 3452 |
| full day | PWL | 19% | 54% | 46% | 86% | 14% | 3452 |
| full week | PWH | 62% | 60% | 40% | 38% | 62% | 727 |
| full week | PWL | 41% | 55% | 45% | 81% | 19% | 727 |

| Window | Pair | Either | Both | Only high | Only low | Neither |
|---|---|---|---|---|---|---|
| RTH | PDH / PDL | 72% | 7% | 37% | 28% | 28% |
| full day | PDH / PDL | 89% | 13% | 44% | 32% | 11% |
| RTH | PWH / PWL | 39% | 0.4% | 23% | 16% | 61% |
| full day | PWH / PWL | 47% | 0.6% | 28% | 19% | 53% |
| full week | PWH / PWL | 91% | 12% | 51% | 29% | 9% |

## Reading it

- **Hit odds are mostly distance.** They are close to the baseline for most levels. Price opening *below* PWL, PDL, the golden pockets or Midnight Open gets back to them more often than the baseline (PWL 45% vs 36%; ES 51% vs 39%). Days that open low tend to have bigger ranges than the last 14 days, which is a likelier cause than attraction, but this was not tested.
- **PDH retested from above breaks more than it holds:** 60% vs 49% (n 481, q 0.0001); above its baseline in 15 of 17 years, but dev 60 / holdout 60 / OOT 51. ES 55% vs 49%.
- **Asia high from below breaks less:** 46% vs 52% (n 1488, q 0.0001); dev 45 / holdout 50 / OOT 42. ES 48% vs 51% (p 0.08).
- Midnight Open from below is rejected on the 5-minute close 55% vs 50% (ES 61% vs 52%). No other level separates from its baseline after a hit.
- **The 5-minute close matters, but at any price, not just at these levels.** The accept / reject gaps in section 3 are the same for the baseline levels.
- Two or three survivors out of dozens of cells, no costs, and OOT was looked at together with the rest: leads to test, not entries.
