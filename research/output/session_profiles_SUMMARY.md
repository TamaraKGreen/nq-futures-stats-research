# Session profile study: summary

NQ futures, four sessions in New York time: **Asia 19:00–02:00 · London 02:00–08:00 · NY AM 08:00–12:00 · NY PM 12:00–17:00**. Dev = Jun 2010 → 2022 (everything was chosen here), holdout = 2023 → 9 Jul 2025, OOT = 10 Jul 2025 → 24 Nov 2026 (held back, looked at once at the end). ES and gold are the cross-checks. Built by `research/stats/session_profiles_p4.py`.

## The short answer

Three things survive. Everything else either does not beat chance or is explained by geometry.

1. **Size carries over.** A big session tends to be followed by a big one and a small by a small, measured against each session's own usual size. A forecast built on that beats "assume a usual-sized session" in every session, in the holdout and again in the OOT window, on NQ and ES. It is weaker on gold.
2. **Up moves hold, down moves get bought** (NQ's upward drift, seen inside sessions). Sessions that sell off from an early high close in their bottom third far less often than chance; the day's low tends to come early and its high late. Same on ES, not on gold, which has no comparable drift.
3. **A set of one-step links** between consecutive sessions that pass every rule. Most are size in one form or another; the rest are 5–10 point effects, such as NY PM closing up 60% of the time after NY AM trends up.

What does **not** survive: the next session's shape or direction from what came before (one step, two steps or the whole day), rotation after two trends, and levels "attracting" price. Level-taking odds are real odds, but a random walk starting from the same place gives the same odds: they come from distance, not from the level.

## 1. Size

### 1a. One-step size links that pass all six rules

Points = how far the rate sits from the next session's own base rate (a third, for size thirds).

| link: previous → next | dev n | dev pts | hold pts | OOT pts | ES pts | gold pts |
|---|---|---|---|---|---|---|
| NY AM -> NY PM: prev small -> next small | 961 | 19.8 | 18.2 | 21.0 | 23.4 | 13.6 |
| London -> NY AM: prev small -> next small | 1053 | 18.4 | 17.9 | 21.9 | 20.1 | 10.2 |
| NY AM -> NY PM: prev big -> next big | 1014 | 18.0 | 11.4 | 8.7 | 22.3 | 10.5 |
| Asia -> London: prev small -> next small | 1049 | 17.0 | 18.1 | 26.2 | 18.6 | 8.3 |
| NY PM -> Asia: prev small -> next small | 995 | 16.7 | 17.5 | 3.3 | 17.4 | 11.9 |
| London -> NY AM: prev big -> next big | 1031 | 16.0 | 13.5 | 20.9 | 19.3 | 6.6 |
| NY AM -> NY PM: prev small -> next big | 961 | -15.1 | -7.1 | -6.5 | -17.3 | -4.6 |
| NY PM -> Asia: prev big -> next big | 997 | 15.1 | 14.1 | 21.8 | 16.8 | 11.9 |
| London -> NY AM: prev big -> next small | 1031 | -14.7 | -11.3 | -15.3 | -17.3 | -6.8 |
| Asia -> London: prev big -> next big | 1012 | 14.2 | 19.8 | 20.4 | 16.9 | 11.9 |
| NY AM -> NY PM: prev big -> next small | 1014 | -14.1 | -11.5 | -6.9 | -16.9 | -10.8 |
| NY PM -> Asia: prev big -> next small | 997 | -13.7 | -13.7 | -21.0 | -13.0 | -8.6 |
| Asia -> London: prev big -> next small | 1012 | -13.1 | -14.9 | -19.2 | -14.2 | -5.9 |
| Asia -> London: prev small -> next big | 1049 | -12.9 | -14.7 | -16.8 | -12.5 | -7.4 |
| NY PM -> Asia: prev small -> next big | 995 | -11.9 | -9.4 | 0.6 ✗ | -11.1 | -7.3 |
| London -> NY AM: prev small -> next big | 1053 | -11.6 | -7.2 | -16.1 | -13.5 | -2.3 |

OOT: 15 of 16 same sign. Every row holds on ES and on gold (gold weaker).

### 1b. Size forecast (range of the next session from the last four)

Median miss = half of sessions land within this % of the forecast. Fit = share of the variation in log range explained.

| symbol | session | hold miss: usual -> forecast | hold fit: usual -> forecast | hold in 80% band | OOT miss | OOT in 80% band |
|---|---|---|---|---|---|---|
| NQ | Asia | 32.1 -> 27.2% | 15 -> 42% | 81.7 | 33.5 -> 28.1% | 80.9 |
| NQ | London | 29.9 -> 27.6% | 13 -> 40% | 82.2 | 29.0 -> 25.2% | 78.9 |
| NQ | NY AM | 28.8 -> 25.4% | 12 -> 30% | 76.1 | 28.2 -> 23.5% | 81.4 |
| NQ | NY PM | 30.7 -> 26.2% | 7 -> 27% | 82.1 | 35.8 -> 31.8% | 73.4 |
| ES | Asia | 32.2 -> 27.3% | 15 -> 44% | 76.9 |  |  |
| ES | London | 31.1 -> 25.9% | 13 -> 48% | 81.0 |  |  |
| ES | NY AM | 31.4 -> 28.1% | 15 -> 39% | 74.4 |  |  |
| ES | NY PM | 32.9 -> 27.3% | 5 -> 31% | 80.3 |  |  |
| gold | Asia | 26.8 -> 25.8% | 32 -> 46% | 78.8 |  |  |
| gold | London | 25.0 -> 24.4% | 17 -> 28% | 80.9 |  |  |
| gold | NY AM | 27.5 -> 27.2% | -2 -> 3% | 81.4 |  |  |
| gold | NY PM | 26.7 -> 25.3% | 9 -> 24% | 82.3 |  |  |

It beats the plain "usual size" in every NQ and ES session in both untouched windows. On gold it helps Asia, London and NY PM but adds almost nothing for NY AM, where gold reacts to 08:30 data and its own open.

### 1c. The session two back still matters for size

Once the last session's size is known, the one before it still shifts the next session's size: 28 of 108 cells pass on NQ, 41 on ES, 14 on gold. For shape it does not (3 of 1309 on NQ, about what chance gives).

Same-day size correlation between sessions, with each session's volatility regime removed: 0.33–0.46 on NQ, 0.37–0.48 on ES, 0.17–0.29 on gold.

### 1d. Relative size (descriptive)

| pair | median × dev | median × hold | later bigger % dev | × if earlier small | × if earlier big |
|---|---|---|---|---|---|
| London / Asia | 1.37 | 1.39 | 71.10 | 1.86 | 0.93 |
| NY AM / London | 1.78 | 1.94 | 87.67 | 2.38 | 1.29 |
| NY AM / Asia | 2.44 | 2.71 | 93.76 | 3.58 | 1.65 |
| NY AM / overnight | 1.41 | 1.58 | 75.51 | 1.90 | 1.10 |
| NY PM / NY AM | 0.81 | 0.79 | 33.03 | 1.00 | 0.62 |
| NY PM / London | 1.48 | 1.60 | 76.39 | 2.03 | 1.04 |
| NY PM / Asia | 2.01 | 2.30 | 88.52 | 2.90 | 1.38 |


## 2. Up moves hold, down moves get bought

### 2a. After the high comes first, how often the session closes in its bottom third

A driftless random walk with each session's real volatility pattern gives the "chance" column.

| session | chance % | NQ dev % | NQ hold % | NQ OOT % | ES % | gold % |
|---|---|---|---|---|---|---|
| Asia | 63.9 | 52.4 | 52.5 | 62.1 | 51.5 | 55.6 |
| London | 63.7 | 53.5 | 52.4 | 53.1 | 52.5 | 56.7 |
| NY AM | 64.2 | 55.9 | 54.6 | 51.7 | 52.6 | 58.9 |
| NY PM | 63.7 | 56.7 | 57.9 | 59.7 | 56.2 | 51.9 |

Rules 1–5 pass on NQ in all four sessions (7–12 points below chance), the holdout agrees, OOT agrees in all four (Asia only just: 62.1% vs 63.9%), and ES shows the same. Gold is closer to chance. No shape definitions are involved, so rule 6 does not apply.

### 2b. Shape patterns against chance (points = share − random-walk share)

| shape | session | dev % | chance % | dev pts | hold pts | OOT pts | ES pts | gold pts | rules 1-3 | OOT same sign |
|---|---|---|---|---|---|---|---|---|---|---|
| Early low, rally, hold | Asia | 23.8 | 19.7 | 4.1 | 3.2 | 6.7 | 4.4 | 0.9 | False | True |
| Early low, rally, hold | London | 23.9 | 19.9 | 4.0 | 2.4 | 6.5 | 4.6 | -0.7 | False | True |
| Early low, rally, hold | NY AM | 21.3 | 18.4 | 2.9 | 3.5 | 1.8 | 3.7 | -0.7 | False | True |
| Early low, rally, hold | NY PM | 19.3 | 15.1 | 4.2 | 8.9 | 4.0 | 4.7 | 0.7 | False | True |
| Sell-off, then recover | Asia | 13.2 | 11.1 | 2.1 | 3.9 | -0.7 | 3.2 | 1.6 | False | False |
| Sell-off, then recover | London | 16.1 | 13.8 | 2.3 | 1.5 | 1.1 | 1.7 | 1.4 | False | True |
| Sell-off, then recover | NY AM | 15.3 | 12.7 | 2.6 | 1.5 | -0.0 | 3.3 | 2.8 | False | False |
| Sell-off, then recover | NY PM | 15.3 | 12.3 | 2.9 | 2.1 | 2.7 | 3.2 | 1.9 | False | True |
| Early high, sell-off, base | Asia | 19.3 | 21.6 | -2.3 | -5.2 | -3.9 | -1.1 | -2.7 | False | True |
| Early high, sell-off, base | London | 18.5 | 23.9 | -5.4 | -5.7 | -6.5 | -4.8 | -2.1 | True | True |
| Early high, sell-off, base | NY AM | 20.0 | 24.6 | -4.6 | -3.5 | -1.9 | -4.6 | -1.6 | False | True |
| Early high, sell-off, base | NY PM | 13.2 | 19.8 | -6.6 | -2.5 | -1.6 | -7.0 | -1.9 | True | True |
| Flat start, then late sell-off | Asia | 14.8 | 17.3 | -2.6 | -1.7 | -0.2 | -3.3 | 2.2 | False | True |
| Flat start, then late sell-off | London | 11.9 | 12.0 | -0.0 | 0.6 | 1.8 | -1.0 | 2.3 | False | False |
| Flat start, then late sell-off | NY AM | 14.8 | 12.6 | 2.2 | 1.1 | -1.1 | 1.5 | -0.1 | False | False |
| Flat start, then late sell-off | NY PM | 17.1 | 17.9 | -0.8 | -3.3 | 0.0 | -1.2 | -1.1 | False | False |

The direction is consistent (early low that rallies above chance in every session, on NQ and ES; early-high sell-offs below), but most gaps are 2–5 points, so by the strict 5-point rule only a few cells make the final list. Read these as the same drift as 2a, seen in the path. NY AM's flat start then late sell-off failed OOT (drop it). Sell-off then recover failed OOT in Asia and NY AM.

### 2c. Where the day's high and low are made (% of days; RW = random walk with each session's real size)

**NQ**

| session | high dev | high hold | high RW | low dev | low hold | low RW |
|---|---|---|---|---|---|---|
| Asia | 14.7 | 13.5 | 18.4 | 22.0 | 19.1 | 17.7 |
| London | 13.1 | 11.5 | 13.4 | 12.5 | 14.9 | 12.8 |
| NY AM | 29.2 | 30.8 | 30.7 | 32.0 | 30.9 | 30.8 |
| NY PM | 43.1 | 44.2 | 37.5 | 33.4 | 35.1 | 38.6 |

**ES**

| session | high dev | high hold | high RW | low dev | low hold | low RW |
|---|---|---|---|---|---|---|
| Asia | 16.9 | 14.3 | 20.6 | 24.4 | 17.8 | 19.7 |
| London | 15.4 | 11.7 | 14.9 | 14.8 | 15.4 | 14.4 |
| NY AM | 25.3 | 27.7 | 26.1 | 27.1 | 26.9 | 26.1 |
| NY PM | 42.4 | 46.3 | 38.4 | 33.7 | 39.9 | 39.8 |

**Gold**

| session | high dev | high hold | high RW | low dev | low hold | low RW |
|---|---|---|---|---|---|---|
| Asia | 28.1 | 27.1 | 26.3 | 27.9 | 31.9 | 25.7 |
| London | 18.8 | 15.7 | 17.6 | 18.2 | 14.8 | 17.1 |
| NY AM | 31.5 | 34.4 | 31.9 | 33.6 | 35.1 | 32.2 |
| NY PM | 21.6 | 22.9 | 24.2 | 20.2 | 18.2 | 25.0 |


Most of this is size: the biggest sessions (NY AM, NY PM) make most highs and lows in a random walk too. The extra is drift: on NQ and ES the low comes in Asia and the high in NY PM more often than chance (4–6 points). Gold does not show it.

## 3. Other one-step links that pass all six rules

✗ = went the other way in the OOT window.

### 3a. A trend session changes how big the next one is

After a trend down the next session is more often big; after a trend up, more often small (NY AM → NY PM, Asia → London, NY PM → Asia). Holds on ES, mostly not on gold. This is size clustering again plus the drift: sell-offs come with bigger, faster sessions.

| link: previous → next | dev n | dev pts | hold pts | OOT pts | ES pts | gold pts |
|---|---|---|---|---|---|---|
| NY AM -> NY PM: prev trend down -> next big | 453 | 17.9 | 2.8 | 22.4 | 20.6 | 4.0 |
| NY AM -> NY PM: prev trend up -> next small | 604 | 14.4 | 11.0 | 22.9 | 13.9 | -3.6 |
| NY AM -> NY PM: prev trend down -> next small | 453 | -13.5 | -1.6 | -12.8 | -13.4 | -2.9 |
| NY PM -> Asia: prev trend down -> next big | 408 | 12.5 | 21.3 | 27.8 | 15.9 | 2.6 |
| Asia -> London: prev trend down -> next big | 370 | 11.9 | 17.8 | 22.7 | 9.7 | 11.1 |
| Asia -> London: prev trend down -> next small | 370 | -11.7 | -9.7 | -21.1 | -7.9 | -2.8 |
| Asia -> London: prev trend up -> next small | 624 | 8.8 | 18.4 | 12.2 | 8.1 | 2.9 |
| NY PM -> Asia: prev trend down -> next small | 408 | -8.2 | -15.6 | -22.5 | -7.2 | 0.6 |
| Asia -> London: prev trend up -> next big | 624 | -8.0 | -9.9 | -11.0 | -5.0 | 3.0 |
| NY PM -> Asia: prev trend up -> next small | 627 | 7.4 | 16.1 | 1.6 | 8.0 | -0.4 |

### 3b. Size of the previous session changes the next one's shape

A big previous session is rarely taken out on both sides (fewer expansions, more inside sessions); a small one often is. Largely mechanical: a wide range is far from the next open on both sides. Holds on ES and gold.

| link: previous → next | dev n | dev pts | hold pts | OOT pts | ES pts | gold pts |
|---|---|---|---|---|---|---|
| London -> NY AM: prev big -> next expansion | 1031 | -12.6 | -8.4 | -13.2 | -8.4 | -13.2 |
| London -> NY AM: prev small -> next expansion | 1053 | 11.2 | 7.7 | 7.4 | 7.4 | 12.9 |
| Asia -> London: prev small -> next expansion | 1049 | 10.6 | 12.0 | 0.4 | 8.9 | 9.4 |
| Asia -> London: prev big -> next expansion | 1012 | -9.9 | -6.7 | -11.1 | -8.1 | -9.0 |
| London -> NY AM: prev big -> next rotation | 1031 | 8.3 | 4.8 | 13.1 | 5.6 | 4.3 |
| London -> NY AM: prev small -> next rotation | 1053 | -7.6 | -7.2 | -10.0 | -5.5 | -6.2 |
| Asia -> London: prev big -> next inside | 1012 | 7.3 | 0.0 | 10.3 | 7.6 | 6.7 |
| NY PM -> Asia: prev big -> next inside | 997 | 5.3 | 10.6 | -0.1 ✗ | 6.0 | 11.9 |
| Asia -> London: prev small -> next rotation | 1049 | -5.2 | -7.0 | -1.3 | -5.2 | -2.9 |

### 3c. Shape to shape, direction and breaks

Small effects (5–10 points). The clearest: after a trend up in NY AM, NY PM closes up too 60% of the time (+10 points; +7 holdout, +5 OOT, also on ES). After a trend in Asia, London more often rotates and rarely expands or trends the same way.

| link: previous → next | dev n | dev pts | hold pts | OOT pts | ES pts | gold pts |
|---|---|---|---|---|---|---|
| NY AM -> NY PM: prev trend up -> next closes same direction | 622 | 10.1 | 6.9 | 4.9 | 10.6 | -1.6 |
| London -> NY AM: prev trend down -> next expansion | 405 | -7.9 | -14.3 | -17.2 | -8.2 | -8.0 |
| Asia -> London: prev inside -> next expansion | 983 | 7.3 | 11.6 | 2.0 | 6.8 | 9.2 |
| NY AM -> NY PM: took prev high from inside -> closes beyond it | 1523 | 7.0 | 2.1 | 3.5 | 5.8 | -4.0 |
| London -> NY AM: prev trend down -> next rotation | 405 | 6.9 | 8.3 | 19.2 | 6.4 | 2.2 |
| NY PM -> Asia: prev rotation -> next inside | 1137 | 6.6 | 12.6 | -7.6 ✗ | 4.8 | 3.8 |
| NY AM -> NY PM: prev trend up -> next rotation | 622 | 6.6 | 10.2 | 7.0 | 7.6 | 6.4 |
| Asia -> London: prev trend up -> next expansion | 648 | -6.0 | -3.9 | -9.3 | -7.7 | -5.5 |
| Asia -> London: prev trend up -> next rotation | 648 | 5.7 | 13.2 | 23.4 | 3.8 | 1.6 |
| NY AM -> NY PM: prev trend up -> next inside | 622 | -5.5 | -6.4 | -5.0 | -5.1 | -8.6 |
| Asia -> London: took prev low from inside -> closes beyond it | 1640 | -5.2 | -5.8 | -9.0 | -7.5 | -1.6 |
| Asia -> London: prev trend up -> next trend up | 648 | -5.2 | -6.5 | -6.2 | -4.8 | 1.9 |


Phase-2 candidates that passed rules 1–3 but were **dropped** at rules 5–6 (3):

| link: previous → next | dev pts | hold pts | OOT pts | ES pts | gold pts | reason |
|---|---|---|---|---|---|---|
| NY PM -> Asia: prev trend down -> next rotation | 6.4 | 4.0 | 3.7 | -0.4 | -3.3 | not on ES or gold |
| NY PM -> Asia: took prev high from inside -> closes beyond it | 6.3 | 10.1 | -3.6 | 0.1 | -0.3 | not on ES or gold |
| London -> NY AM: prev expansion -> touches prev low | 5.2 | 3.8 | -5.4 | -0.1 | 0.9 | not on ES or gold |

## 4. What did not survive

| claim | what the data say |
|---|---|
| Rotation after two trends | Trend after two trends 30.5% vs about 33%; three trends in a row 3.3% vs 3.6% expected. Rare because trends are 1 in 3, not because of rotation. |
| Next session's shape from earlier sessions | Cramér's V 0.07–0.10 for one step; 3 of 1309 two-step cells pass; no day path differs from chance (NQ, ES, gold). |
| Next session's direction | Pairs of sessions close the same way 48.7–52.4% of the time (50% = unrelated). One lead (big NY AM, flat start then late rally → NY PM up 68%) had 17 OOT cases: unconfirmed. |
| Levels attracting price | Touch rates of the previous session's high, low, mid and open are within about 1 point of a direction-free benchmark. |
| Level-taking odds in the explorer | 200 candidates, very stable (OOT agrees on 93 of 101), but they fail rule 4: they are distance from the open, not an edge over a random walk. |
| nqstats Noon Curve / IB breaks by session | Replicated (72.1% vs 72.8% opposite halves), but a random walk with the same volatility pattern gives nearly the same numbers. |
| Decision points 02:00 / 08:00 / 12:00 | Chance of a new day high / low later depends on where price sits in the day's range; the random walk matches within a few points. |

## 5. How many things were tested

- Phase 2 (one-step transitions and levels): 562 rows; 50 passed rules 1–3; 47 passed all six.
- Sequences ("if Asia / London do X"): 2985 rows; 340 passed rules 1–3; the size ones repeat the phase-2 size links, the level ones fail rule 4.
- Phase 3 two-step cells: 1309 shape + 108 size on NQ.
- Shape patterns: 24 shape × session shares; timing: 4 sessions × several measures; size forecast: 4 models × 3 symbols.

With a few thousand tests, a few hundred will clear a 95% interval by luck. The holdout and the ES / gold checks filter those out. Of the 47 phase-2 links on the final list, 44 also pointed the same way in the OOT window; 3 did not (NY PM -> Asia: prev rotation -> next inside; NY PM -> Asia: prev big -> next inside; NY PM -> Asia: prev small -> next big). Those are the weakest entries.

## Files

`session_profiles_phase{1,2,3}_{nq,es,gc}.txt`, `session_patterns*.txt`, `session_sequences.txt`, `session_size_forecast*.txt`, `session_relative_size*.txt`, `session_oot_check.txt`, `session_profiles_phase4_rows.csv` (every phase-2 candidate with each rule).
