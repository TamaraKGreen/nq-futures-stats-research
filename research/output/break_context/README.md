# Range breaks in context: NQ / ES / GC, 15 years

Descriptive statistics only: break probabilities, extension beyond the broken edge (MFE), depth back into the range
(MAE from the edge), timing, sequence and end state. Every figure is split by the context from the
[range-size study](../range_descriptive/README.md) and shown next to a **geometry baseline**. There are no entries,
stops or risk:reward figures.

**Explorer page:** `research/ranges/break_context/explorer/` (open `index.html` through a local web server, e.g.
`python3 -m http.server` in that folder; the published copy is linked from the session). Every number in it comes from
the `summary_<sym>.csv.gz` files here.

## How it's built

| Step | Script | Output |
|---|---|---|
| 1. Events | `research/ranges/break_context/build.py` (engine: `engine.py`, numba) | `events_<sym>.parquet`, one row per range (~1.9M rows, not committed) |
| 2. Summaries | `summarise.py` | `summary_<sym>.csv.gz`: every measure × context bucket × horizon × break definition × period, actual and baseline; `summary_slots_<sym>.csv.gz`: the same per time-of-day slot (15m-4h, full sample) |
| 3. Ranking, pairs | `rank.py` | `importance.csv.gz`, `pairs_<sym>.csv.gz` |
| 4. Explorer data | `export_explorer.py` | `explorer/data/*.gzb64.txt` (gzip JSON as base64 text, because the artifact host serves text types only and caps a version at 256 MiB; `meta.json` plain) |

`rebuild.py` runs the whole chain, including the IB labels (`ib.py`), HTF columns (`htf.py`) and the NQ / ES
cross-market column (`cross.py`):

```bash
python3 research/scripts/build_15y.py                          # if futures_1min_15y.parquet is missing
python3 research/ranges/break_context/rebuild.py build         # ~2 min per symbol
python3 research/ranges/break_context/rebuild.py summ nq       # ~1 hour per symbol; at most 2 in parallel (~5 GB each)
python3 research/ranges/break_context/rebuild.py post
python3 research/ranges/break_context/export_explorer.py
python3 research/ranges/break_context/forming.py nq es gc     # forming ranges, ~2 min in all
python3 research/ranges/break_context/export_forming.py
```

**Ranges:** daily (18:00-17:00 ET), Asia (18-02), London (02-08), overnight (18:00 → RTH open), RTH (GC: COMEX
08:20-13:30), plus 4h, 1h, 30m and 15m clock bars. Valid Mon-Fri sessions only, same rules as the range study.

**Look forward:**
- 1×, 2× and 4× the range length, in CME trading minutes (weekends and the 17:00 break skipped). 15m-4h ranges
  never look past their own session.
- Natural end points: session end (15m-4h, Asia, London, overnight), RTH open (Asia, London), 11:00 (overnight),
  next RTH close (RTH) and end of week (daily).
- Clock end points for 15m-4h ranges: **11:00** and **RTH close** (NQ / ES 16:00, GC 13:30), counted only for ranges
  that end before that time.

**Time-of-day slots:** 15m-4h ranges are also summarised one clock slot at a time (range start, New York): 4h all
six blocks, 1h 02:00-15:00, 30m 07:00-15:30, 15m 08:00-11:45. Full sample, actual and baseline, every context except
time of day.

**Break definitions:**
- **touch**: the first 1-minute bar beyond an edge. A bar beyond both edges is ambiguous and excluded (0.1-0.3%).
- **close**: the first close beyond an edge of a confirmation bar. That's the range's own bar for 15m / 30m / 1h
  ranges, and a 1-hour bar for 4h, session and daily ranges.

**Measures:** in range widths (w), oriented to the broken side.
- **Extension** = distance beyond the broken edge.
- **Depth** = distance back into the range from the broken edge: 0.5 = mid, 1 = far edge.
- Retracement targets are checked from the minute *after* the break minute, because inside one bar the order of
  high and low is unknown.
- "Extension before mid" and "depth before 1 w" include the minute that hits the target, so they're conservative.
- **Takes the high / low** (every range, not only after the first break): trades above the high / below the low by
  the end of the window. Near side = the edge the range closed nearer to (ranges closing exactly at mid are left out
  of near / far). Also: both, neither, near only, far only, far side first, and the time to each.
- **Retest then go**: after the first return to the broken edge, a later minute 0.5 w / 1 w beyond it. Given as a
  share of all breaks and of breaks that retest; plus "1 w before any retest".
- **MFE timing**: minutes from the break to the minute that set the window's largest extension, also as a share of
  the minutes left in the window (early = first quarter, late = last quarter).
- **Visits beyond the edge**: the break is visit 1; each later trade beyond the edge after a 1-minute close at least
  0.1 w back inside the range adds one (the buffer stops edge chop counting).

**Context:** all known when the range closes.
- size vs recent normal, and size vs implied move
- prior-day VIX, and realised-volatility quintile
- previous range vs its normal
- overnight range vs normal (ranges from the RTH open on)
- day's range used so far, vs the 20-day median daily range
- time of day, weekday
- close position (thirds), range candle direction
- close vs the prior-day range
- candle anatomy: high or low first, body share of the width, long upper / lower wick, volume-POC third (by
  1-minute closes)
- sweep of the previous range of the same kind (CRT: swept its high / low and closed back inside, or closed beyond)
- news days: FOMC (Fed calendar, 14:00 ET) and NFP (08:30 ET, `research/scripts/build_nfp_dates.py`: the BLS
  release rule plus checked exceptions, e.g. the 2013 and 2025 shutdowns), and whether the release came before,
  inside or after the range. CPI days are not included: bls.gov refuses automated downloads and CPI has no fixed rule.
- IB only: did the 30-minute opening range break up, down, both or neither in the second half hour

**Geometry baseline:** each range is paired with a random other session's range at the same clock slot in the
same year. That session's real 1-minute forward path is re-anchored on this range's close and scaled by the two
ranges' recent normal size. This keeps:
- real path behaviour (fat tails, time-of-day volatility)
- this range's own geometry (its width relative to normal, where it closed)

It removes any link between this range and what follows. **Actual minus baseline is what's left once geometry and
ordinary volatility are taken out.**

**Uncertainty and robustness:**
- Proportions get cluster-robust standard errors, clustered by session.
- "Year agreement" = the share of years in which a bucket differs from that year's overall rate in the same
  direction as the full sample.
- 2010-21 (development) and 2022-26 (check) are reported side by side.

---

## Findings

Figures below are the **2× look-forward with touch breaks** unless stated. The explorer has every other combination.

### 1. Unconditional break statistics are mostly geometry

With no context applied, actual and baseline are within a few points on nearly everything: break rate, which side
breaks first, median extension, the chance of reaching 1 w, and the chance of the mid. For NQ 1-hour ranges:

| NQ 1h, 2× | Actual | Baseline |
|---|---|---|
| Breaks either side | 93.9% | 90.3% |
| First break is up | 53.1% | 53.1% |
| Reaches 1 w beyond | 32.0% | 34.3% |
| Back to the mid | 53.4% | 55.1% |
| Back to the far edge | **27.8%** | **32.9%** |
| Mid before 1 w extension / 1 w before mid | 48.9% / 24.2% | 49.1% / 23.3% |
| Median extension / median depth | 0.61 w / 0.54 w | 0.62 w / 0.59 w |

"First break up 53%", "mid 53%" and "1 w 32%" are what a path with the same volatility gives anyway, given where the
range sits. Those headline numbers aren't evidence of an edge in themselves.

**The one consistent gap: the far side holds more than geometry says.** Across all intraday ranges and all three
symbols, after a break the far edge trades 4-6 points less often than the baseline:

| Far edge also breaks (2×) | 15m | 30m | 1h |
|---|---|---|---|
| NQ actual / baseline | 22.6 / 29.5 | 23.9 / 30.6 | 26.8 / 32.9 |
| ES | 20.0 / 29.5 | 22.0 / 30.9 | 25.4 / 32.8 |
| GC | 21.4 / 28.1 | 22.4 / 28.6 | 25.2 / 29.9 |

Depth beyond 1 w is thinner in the same way. Once a short range breaks, price tends to move away from the far edge,
rather than wander back through the range as a same-volatility path would.

The break bar (the 15m / 30m / 1h bar containing the touch) closes back inside on **43-47%** of touches, vs 41-43%
in the baseline. Touches fail slightly more often than geometry predicts, but the effect is small.

### 2. Range size vs recent normal is the strongest context, and it holds out of sample

In the baseline, a narrow range (in widths) extends a long way, because ordinary volatility is large next to a small
range. In reality, a narrow range is followed by a quieter-than-normal path, and a wide range by a busier one. That's
the persistence found in the range study.

| NQ 1h, 2× | Reaches 1 w beyond | | Back to mid | | Far edge | |
|---|---|---|---|---|---|---|
| size vs normal | actual | baseline | actual | baseline | actual | baseline |
| < 0.6× | 48.4% | 59.2% | 66.4% | 76.3% | 43.1% | 57.7% |
| 0.6-0.8× | 38.5% | 45.0% | 59.9% | 66.8% | 33.9% | 43.6% |
| 0.8-1.0× | 33.4% | 36.1% | 55.0% | 59.0% | 28.6% | 34.8% |
| 1.0-1.25× | 29.2% | 28.4% | 50.9% | 50.9% | 25.2% | 26.9% |
| 1.25-1.6× | 24.6% | 20.8% | 47.4% | 43.1% | 21.2% | 19.5% |
| ≥ 1.6× | 18.4% | 11.8% | 40.8% | 28.9% | 15.2% | 10.2% |

- In widths, **narrow ranges still extend and retrace further than wide ones**, so the raw ranking is real.
  The gradient is much flatter than geometry alone predicts: actual 48% → 18% for 1 w, against a baseline
  59% → 12%.
- For **wide ranges (≥ 1.6×)** the mid comes back 12 points more often than the baseline (41% vs 29%), and 1 w
  extension is 7 points more likely. Volatility stays high after a big range.
- The same pattern shows on NQ and ES at every timeframe from 15m to daily, and on GC from 15m to 4h. GC's
  daily ranges barely differ from the baseline. Size vs implied
  move gives the same picture. The size-vs-normal effects point the same way in both periods 82% of the time.

### 3. Day's range used so far: the more used, the more retracement, beyond geometry

For 15m-4h ranges, a day that has already used more of its usual range sees more mid retracements *and* more
extension than geometry predicts. A big day stays active:

| NQ 1h, 2× | Back to mid (actual / baseline) | 1 w beyond (actual / baseline) |
|---|---|---|
| < 25% used | 54.7 / 60.8 | 36.4 / 41.2 |
| 50-75% | 54.0 / 53.8 | 29.6 / 31.6 |
| 100-150% | 47.6 / 43.1 | 24.4 / 23.4 |
| ≥ 150% | 46.1 / 36.1 | 23.5 / 16.6 |

This holds in both periods 75% of the time. It isn't exhaustion in the sense of "no more range": after 150% of a
normal day, the next break still reaches 1 w a quarter of the time.

### 4. Time of day matters mostly through geometry

Time-of-day buckets are the most stable split (93% agree in both periods), but most of the variation is matched by
the baseline. For example, NQ 15m ranges at 09:00 and 09:15 return to their mid 82% and 78% of the time, against
baselines of 79% and 74%. The 09:30 open arrives inside the window and runs through both edges.

### 5. Previous range, overnight, VIX and realised regime: visible, but less stable

- **Previous range ≥ 2.2× normal:** the current range's mid comes back 9-18 points more often than geometry
  predicts, and 1 w extension is 6-17 points more likely. Same direction across symbols and timeframes.
- **Overnight range vs normal (ranges from the RTH open):** quiet overnight → fewer mid returns and less extension
  than geometry. Busy overnight → more of both, by 5-11 points.
- **VIX 25+:** a few points more mid retracement on NQ/ES.

These look consistent in the full sample. But fewer of them point the same way in both 2010-21 and 2022-26: about
40% for previous range, and 12-17% for overnight, VIX and realised regime. Treat them as descriptive, not stable.

### 6. Location vs the prior day mostly sets direction, which is geometry

An RTH range that closes above the prior-day high breaks up first 90% of the time (baseline 87%), and one below the
prior-day low 20% (baseline 19%). That's almost all position. One gap beyond geometry: when the range sits above
PDH, its mid comes back far less often than the baseline says (NQ RTH 13.5% vs 25.5%, 1h −6 points). When it sits
below PDL, mid retracement is 4-9 points *more* likely on NQ/ES. That's an asymmetry consistent with the long-run
upward drift.

### 7. Touch vs close breaks

A close-confirmed break (NQ 1h, 2×) happens on 71% of ranges, against 94% for touches. After confirmation:
- the edge is revisited 38% of the time
- the mid 17%
- 1 w extension follows 42% (baseline 46%)

Confirmation filters out the touches that fail, at the cost of starting later. The extension that follows is still
slightly *below* the geometry baseline.

---

## Stage 4: more context (levels, VWAP, averages, structure, flow, break-time)

Added 32 range-close variables and 8 measured at the break (full list and buckets in the explorer's context menu).
Range-close variables:
- location vs prior day / week / month, Asia / London / overnight and the prior-day value area
- the 18:00, midnight, RTH and weekly opens, and displacement from the 18:00 open
- session and RTH VWAP z-scores
- 20/50 EMA on the range's own timeframe; daily 20/50/200 SMA position, distance and slope
- inside / outside, NR4 / NR7, net move over the last 10 ranges, and how the previous range(s) broke
- range volume vs normal; NQ order-flow imbalance; VIX ÷ VIX3M

At-the-break variables:
- how soon the break comes
- 5-minute speed and volume into the break vs that minute-of-day's normal
- hour
- room to the next key level, and what that level is
- room to the next VWAP band
- whether the other index (NQ ↔ ES) has already broken

New outcome measures: the "room to run" set (reaches the next key level, before the mid or not, how far past it,
and whether a 1-minute close comes back on the near side).

Outputs: `importance.csv.gz` ranks every variable per symbol × range × look-forward × break definition × measure.
`pairs_<sym>.csv.gz` crosses the six top-ranked variables. Both are in the explorer as "What matters most" and "Two
contexts at once".

### 8. Most new location variables change direction, not outcomes

On NQ 1h (2×, touch), the mid comes back on 52–55% of breaks and 1 w extension follows on 30–35%, whichever side
of VWAP, the 20/50 EMAs, the daily SMAs or the prior-week range the range closed on. The baseline paths for the
same buckets swing by up to 10 points, so these variables show a large "beyond geometry" score that comes from the
baseline moving, not from the real data. Year agreement for them is often near 50%.

Read them as: real outcomes are flatter across location than geometry would suggest. What they do move is the
direction of the first break, and that is the same in the baseline (for example NQ 1h above +2 sd session VWAP:
90% up, baseline 91%). NQ order-flow imbalance behaves the same way: strong buy imbalance → 82% first break up,
baseline 81%. It is a proxy for where the range closed.

### 9. Range volume and compression are mostly range size

NR7 / NR4 and inside ranges show big raw effects (NQ 1h NR7: 1 w extension 45% vs 28% for no compression). The
baseline matches them almost exactly, because these are small ranges. Range volume vs normal ranks highly on its own
too. Once range size is held fixed (pairwise grid), volume moves the mid-return rate by only 0–8 points.

### 10. Key levels are neither magnets nor walls

The next structural level beyond the broken edge is reached at the same rate as on the baseline paths (mostly within ±2
points, at most ±4). Distance sets it:

| NQ 1h, 2×, touch | reaches level | baseline |
|---|---|---|
| < 0.25 w away | 89% | 86% |
| 0.25–0.5 w | 66% | 65% |
| 0.5–1 w | 45% | 45% |
| 1–2 w | 21% | 25% |
| ≥ 2 w | 3% | 4% |

Levels very close to the edge are reached slightly more often and earlier (before the mid +4–6 points). Far ones
are reached slightly less. After reaching a level, a 1-minute close back on the near side happens on 80–95% of
breaks, but 1–5 points *less* often than on the baseline paths. A level that trades tends to hold slightly better
than a random price at the same distance, not worse. Room to the next level barely changes the mid-return or
extension rates of the break itself.

### 11. At the break: speed matters for extension, timing is geometry

- **Break speed / volume.** These look like the strongest break-time variables against the baseline, but the
  baseline is not a fair comparison here: a fast baseline path means a volatile day that this range's size cannot
  see. Compare buckets with each other instead, within a range-size bucket. On NQ 1h with ranges at 0.8–1.0× normal,
  1 w extension rises from 30% (slow) to 52% (2–3× normal speed), while the mid comes back on 51–58% across speeds.
  Fast breaks run further without adding the extra retracement a purely more-volatile path would.
- **How soon the break comes.** Early breaks (first 25% of the range's length) see more mid returns and more 1 w
  extension (NQ 1h 60% / 37%) than breaks after 1× (25% / 13%). That is mostly time left in the window, matched
  by the baseline.
- **NQ vs ES.** NQ breaks after ES has already broken the same way on 50% of NQ 1h breaks, before ES on 45%,
  opposite on 5%. Raw outcomes differ by only 1–3 points between these groups.

### 12. Higher-timeframe alignment: no directional edge, a small follow-through edge

For every 1h, 30m and 15m range: the last 4h block and the last 1h bar that had closed before the range started
(`htf.py`). Bull / bear = body above / below 10% of the bar's width, otherwise doji. The 4h and 1h agree on 44% of
NQ 15m ranges (25% both bull, 19% both bear).

**Direction.** When the prior 4h and 1h agree, the next 15m / 30m range breaks first *in their direction* only
47–49% of the time on all three symbols. Requiring strong candles (body > 50% or > 70% of the range) doesn't change
this. The geometry baseline gives the same figure. What decides the first break is where the small range itself
closed:
- NQ 15m, HTF bull, range candle up: 71.5% break up (baseline 72.6%)
- HTF bear, range candle up: 72.9% break up
- HTF bull, range candle down: 29.7% break up

**Follow-through after the break** (2×, touch, share reaching 1 w beyond / back to the mid):

| | with HTF | against HTF | baseline with / against |
|---|---|---|---|
| NQ 15m | 31.1% / 50.7% | 29.5% / 50.1% | 32.6 / 32.5 · 52.0 / 52.0 |
| NQ 15m, strong HTF bars (> 50%) | 30.4 / 50.7 | 28.1 / 50.9 | 31.9 / 31.8 |
| ES 15m | 32.3 / 51.0 | 30.9 / 49.5 | 31.7 / 31.4 |
| GC 15m | 31.3 / 51.1 | 28.4 / 47.9 | 30.4 / 30.0 |
| GC 15m, strong HTF bars | 30.6 / 51.8 | 26.0 / 47.4 | 27.9 / 28.0 |

Breaks against the higher timeframe extend a little less than breaks with it: 1–3 points normally, 2–6 points when
both higher-timeframe bars were strong. The gap is largest on gold. Year agreement for this is 70–100%. Mid
returns hardly change on NQ / ES. On GC, against-HTF breaks are quieter in both directions (fewer mid returns and
less extension). At 4× the range length the difference has gone. Close-confirmed breaks show the same 2-point gap
(41.3% vs 39.2% on NQ 15m).

Read it as: higher-timeframe direction tells you nothing about which side breaks, and only a little about how far
a break runs once it has happened.

**Retracements back into the range** barely depend on higher-timeframe direction on NQ / ES. On NQ 15m (2×,
touch), breaks with vs against the HTF:
- come back to the broken edge 91.3% / 91.6%
- to the near quarter 69.9 / 69.8
- to the mid 50.7 / 50.1
- to the far quarter 35.2 / 34.2
- to the far edge 25.0 / 24.1

Median depth is 0.50 w in both cases, and median depth before a 1 w extension 0.11 w in both. NQ 1h against the
prior 4h: mid 53.8% with the 4h vs 52.9% against it. The one consistent difference is gold: breaks against the HTF
retrace less (GC 15m: mid 47.9% vs 51.2%, far edge 22.7% vs 25.0%, median depth 0.46 vs 0.50 w; 86–100% of years
agree, in both periods). Against-HTF gold breaks are simply quieter after the break. The general stage-3 pattern
holds in every bucket: real retracements past the mid stop short of the baseline (far edge about 24–25% vs 29–30%).

### 13. Initial balance: rejected vs accepted first tests

The initial balance (IB) is the first RTH hour: NQ / ES 09:30–10:30, GC (COMEX) 08:20–09:20. Range type `ib`
(`ib.py`). The **first test** is the first 1-minute bar after the IB closes that trades beyond the IB high or
low. It is **rejected** if the 5-minute bar holding that touch closes back inside the IB, and **accepted** if it
closes beyond. Natural windows run to the RTH close and to the session end. The geometry baseline (another IB
from the same year, its path re-anchored here) is classified the same way, so its rejected / accepted rows show
what the label implies on a random path. Brute-force check of the labels against raw minutes: 0 mismatches in
1,500 NQ sessions.

**How often the first test is rejected** (touch break by the RTH close: NQ 95.8%, ES 97.8%, GC 95.0%; median 15–18
minutes after the IB):

| | NQ | ES | GC |
|---|---|---|---|
| rejected, real (dev / test) | 46.6% (47.2 / 45.4) | 48.4% (47.8 / 49.6) | 49.7% (49.9 / 49.4) |
| rejected, baseline | 51.7% | 52.2% | 50.0% |

On NQ and ES, the first IB test closes its 5-minute bar beyond the edge about 4–5 points more often than a random
path. That holds in both periods and in 5 of the 6 IB-width buckets (NQ: 42–48% rejected vs 50–53% baseline;
only the narrowest IBs, under 0.6× normal, match). Gold matches the baseline.

**What follows, by the RTH close** (touch, all years; real / baseline):

| NQ | n | back to IB mid | to far side | 1 w beyond | ends beyond | median time to mid |
|---|---|---|---|---|---|---|
| rejected | 1,810 | 56.2 / 56.4 | 27.4 / 30.2 | 20.4 / 24.2 | 47.6 / 47.3 | 55 min |
| accepted | 2,073 | 43.4 / 45.2 | 20.5 / 22.7 | 28.0 / 33.1 | 55.8 / 56.6 | 90 min |
| IB high rejected | 1,012 | 52.6 / 54.5 | 25.5 / 30.1 | 17.1 / 23.0 | 50.9 / 52.2 | |
| IB low rejected | 798 | 60.8 / 58.6 | 29.7 / 30.2 | 24.7 / 25.6 | 43.5 / 41.1 | |
| IB high accepted | 1,105 | 39.6 / 43.9 | 19.1 / 24.6 | 23.1 / 29.5 | 59.7 / 58.6 | |
| IB low accepted | 968 | 47.8 / 46.6 | 22.1 / 20.4 | 33.6 / 37.5 | 51.3 / 54.1 | |

| back to IB mid by RTH close (real / baseline) | ES | GC |
|---|---|---|
| rejected | 60.9 / 61.2 | 64.6 / 61.8 |
| accepted | 49.6 / 50.4 | 47.8 / 48.9 |

- **A rejection is worth about 11–17 points more mid-returns than an acceptance, and nearly all of that is
  location.** A 5-minute close back inside already puts price nearer the mid. On a random path the same label
  gives 11 points on NQ (56.4 vs 45.2) and 11 on ES; real data gives 13 and 11. Gold is the exception: 17 points
  real vs 13 baseline (rejected: 64.6% vs 61.8%), in both periods (dev 63.4 / test 66.3).
- **The gap is stable.** NQ rejected → mid is 56.3% (dev) / 56.0% (test); accepted is 43.7 / 42.8. Year
  agreement on the mid split is 93–100% on all three.
- **Neither label buys extension.** After an acceptance, NQ reaches 1 w beyond 28% of the time, and after a
  rejection 20%. Both are below the baseline (33 / 24). That is the general pattern (real IB breaks run less far
  than random paths, see below), not something the acceptance adds.
- **Rejected tests often break again.** After a rejection, price still gets 0.5 w beyond the tested edge 48% (NQ)
  to 52% (ES / GC) of the time by the RTH close. It reaches the opposite edge 27–35% of the time.
- **IB low vs high.** Rejected IB lows return to the mid more than rejected IB highs (NQ 60.8 vs 52.6). The
  baseline shows most of that gap (58.6 vs 54.5), so it is mostly upward drift. Accepted IB highs on NQ return to
  the mid 4 points less than the baseline (39.6 vs 43.9) and reach the far side 5 points less.
- **The first hour after the IB is quieter than the baseline.** Within 60 minutes, NQ rejected tests reach the mid
  26.6% (baseline 34.4), and accepted tests extend 1 w 5.8% (11.9). By the session end, mid rates match the
  baseline (rejected 57.9 / 57.2, accepted 45.2 / 46.9), but 2 w extensions stay lower (accepted 7.0 / 11.8).

**By IB width** (vs the trailing median; NQ real, back to mid by RTH close, rejected / accepted): under 0.6× 76 /
64, 0.6–0.8× 62 / 50, 0.8–1.0× 56 / 47, 1.0–1.25× 54 / 39, 1.25–1.6× 54 / 33, 1.6× and over 38 / 37. Narrow
IBs get back to the mid far more often, simply because the mid is closer in points. The baseline mis-scales here:
it does not carry today's volatility into the donor path. It overstates follow-through on narrow IBs (under 0.6×:
1 w beyond 29% real vs 53% baseline) and understates mid-returns on wide ones (1.6× and over: 38% vs 21%). Read
the width splits as real rates, not as beyond-geometry effects. The same applies to speed into the test: fast
tests (1.25–3× normal) reach both mid and extension less than the baseline, slow tests more. That is the
volatility-scaling limit noted for stage 4.

**What doesn't separate them.** With about 3–4k first tests per symbol, the importance scores for the IB sit at
noise level (beyond-geometry 4–6 points for almost every context, low hold rates). None of VWAP, the moving
averages, prior-day location or week location separates rejected from accepted outcomes reliably. In the explorer,
pick "Initial balance" and the "IB high / low rejected or accepted" context. The pairwise grid crosses it with IB
width, time of the test, speed, volume, overnight range and NQ vs ES.

---

### 14. Clock horizons, time-of-day slots and "takes the high / low"

New in the engine: look-forward to **11:00** and to the **RTH close** for 15m-4h ranges; every 15m-4h measure for
**one clock slot at a time**; and, for every range, whether price **takes the high / takes the low** by the end of
the window, oriented to the side the range closed nearer to. These are the numbers the hourly and opening-range
indicators quote, now next to the geometry baseline.

NQ, 1-hour ranges, touch, by the RTH close. Actual (actual − baseline, points):

| Range | Takes near side | Takes far side | Both | Neither | Far side first |
|---|---|---|---|---|---|
| 02:00-03:00 | 95.5 (+0.2) | 87.9 (+2.9) | 83.4 (+2.9) | 0.0 | 27.1 |
| 08:00-09:00 | 91.5 (+0.4) | 76.6 (+2.8) | 68.3 (+2.3) | 0.2 | 25.8 |
| 09:00-10:00 | 86.3 (+3.3) | 49.5 (+1.3) | 36.7 (+1.4) | 0.8 (−3.2) | 22.0 |
| 10:00-11:00 | 81.1 (+1.9) | 41.9 (−0.1) | 25.9 (−2.4) | 2.9 (−4.2) | 21.3 |
| 12:00-13:00 | 83.2 (+1.7) | 48.6 (−0.6) | 33.6 (−2.1) | 1.6 (−3.5) | 23.0 |
| 14:00-15:00 | 74.3 (+1.0) | 29.6 (−3.5) | 13.4 (−6.9) | 9.6 (−4.4) | 19.0 |

NQ 15-minute 09:30 range, by 11:00: near side 83.0% (+2.6), far side 44.1% (+0.4), both 28.6%, neither 1.4%.
ES and GC look the same.

- **Which side gets taken is geometry.** The side a range closed nearer to is taken 75-95% of the time and the
  baseline gives the same within 0-3 points, in every slot and on all three markets. The far side is taken first on
  roughly a fifth to a quarter of ranges.
- **Both / neither sit below the baseline**, from about −2 points overnight to −7 in the afternoon, mostly
  in RTH. Actual ranges take exactly one side more often than a random path of normal size. This is most likely
  volatility clustering, which the baseline doesn't carry (it is scaled to the slot's normal size, not to today's).
  Read it as "today's volatility persists", not as a directional effect.
- **Range size is the one context that moves the far side beyond geometry**, as in section 2. NQ 09:00-10:00 by
  the RTH close: ranges ≥ 1.6× normal take the far side 34.7% vs a 20.7% baseline, and < 0.6× ranges 66.4% vs 72.9%.
  A big range is followed by a big afternoon more often than its normal size implies (the same clustering).
- Per-slot views in the explorer keep the main measures, full sample only. Ladders, the period split, the ranking
  and the two-way grid are only computed over all slots.

Rebuild notes: adding the IB to the main build redrew the baseline's random partner sessions. Actual figures for
every range type are unchanged; baseline figures moved within their noise (larger shifts only in small buckets).

### 15. Retest then go, MFE timing, visits; candle anatomy, previous-range sweep, news days, ORB → IB

New measures (every break, oriented to the broken side): **retest then go** (back to the broken edge, then 0.5 w /
1 w beyond it later), **MFE timing** (when the window's largest extension is set) and **visits beyond the edge**
(trips beyond the edge separated by a 1-minute close at least 0.1 w back inside). New contexts: which came first,
the range high or low; body share; long wick; volume-POC third; sweep of the previous range (CRT); FOMC / NFP days and
release timing; and, for the IB, the 30-minute opening range. Checked against raw 1-minute bars on 2,000 ranges
each (NQ 1h, ES 4h, GC 15m): 0 mismatches for side, break time, visits, MFE time, retest-then-go and the anatomy
contexts.

NQ, touch breaks, to the session end. Actual (baseline):

| Range | Retest, then 1 w | 1 w before any retest | MFE time, median | MFE in first quarter | Visits, median | 2+ visits |
|---|---|---|---|---|---|---|
| 15m | 79.0 (77.1) | 10.8 (10.9) | 286 min (282) | 28.2 (28.2) | 7 (8) | 90.1 (90.0) |
| 1h | 65.8 (64.5) | 5.9 (5.8) | 277 min (272) | 28.9 (29.3) | 5 (6) | 85.8 (85.9) |
| 4h | 48.1 (48.2) | 3.7 (3.1) | 257 min (247) | 31.2 (31.2) | 4 (4) | 78.9 (79.2) |
| IB | 21.1 (26.3) | 3.5 (2.5) | 114 min (115) | 39.6 (38.8) | 2 (2) | 68.8 (70.3) |
| RTH | 18.1 (22.9) | 3.2 (2.6) | 437 min (524) | 28.5 (26.6) | 2 (2) | 70.5 (68.9) |
| London | 5.2 (8.2) | 3.5 (3.0) | 18 min (21) | 41.7 (39.4) | 1 (1) | 42.2 (46.2) |

- **Almost every break is retested; running 1 w without a retest is rare** (3-11%) and matches the baseline. So
  "retest, then go" is close to "goes" for intraday bars, where it runs 1-3 points above the baseline on 15m-1h.
  Session ranges (Asia, London, overnight, RTH, IB, daily) retest-then-go **2-6 points less** than the baseline on
  NQ and ES (gold 0-3): after the retest, session breaks run on less often than a normal-sized random path would.
- **MFE timing is geometry.** The largest extension comes, on median, around the middle of the remaining window
  and the early / late split is the same as the baseline within 1-2 points.
- **Visits:** real breaks make slightly fewer separate trips than the baseline (median 5 vs 6 on 1h, 7 vs 8 on 15m)
  — the same volatility-clustering effect as the both / neither result in section 14.

Contexts (touch, 2× the range length, actual − baseline gap in points):

- **Candle anatomy is geometry.** High-or-low first, body share, long wick and volume-POC third move direction (a
  range that made its low first closes high and breaks up 70% of the time) but sit within about 2 points of the
  baseline on mid-return, 1 w extension, both sides and visits, on 15m and 1h and all three markets. Full-body
  candles (≥ 75%) show +2-3 points on 2+ visits.
- **Previous-range sweep (CRT): nothing on intraday bars; something on equity daily ranges.** On 15m / 1h every
  bucket is within about 3 points. Daily NQ and ES: a day that **closed above the prior high** extends 1 w after its
  break about 6 points less than the baseline (NQ −5.7, ES −5.8) and comes back to the mid less (−4 / −7); a day
  that **closed below the prior low** or **swept the prior low and closed inside** extends about 5 points more
  (+5.4 to +5.6). About 600-1,250 breaks a bucket, so ±3-4 points of noise; gold doesn't show it.
- **News days.** A release **inside** a 15m / 1h range (08:30 NFP, 14:00 FOMC) makes the break two-sided: the
  other side also breaks +9 to +16 points over the baseline and 2+ visits +9 to +24 (NQ and ES on 15m and 1h, GC on
  15m); 15m mid-returns +11 to +16. Only 160-320 breaks a bucket. Ranges just **after** the release (15m) lean the same way, by 3-6 points.
  Whole-day FOMC / NFP flags move little. IB on FOMC days (about 100 breaks) shows fewer two-sided breaks, but the
  sample is small. CPI days aren't in the calendar yet.
- **ORB → IB.** Whether the first 30 minutes broke up, down, both or neither mostly sets the IB break's direction
  (up-only → first IB break up 74-81%). When the opening range broke both ways, the IB break makes more repeat
  visits on all three markets (2+ visits +8.5 to +9.1) and the other IB side breaks more often (+2.7 to +5.3); the
  mid-return gap is mixed (NQ +9.8, GC +2.5, ES −1.0). About 160 breaks per symbol.

### 16. Forming ranges: what happens after a range is ¼, ½ or ¾ done

`forming.py` stops every range at ¼, ½ and ¾ of its length and asks what the rest does to the high and low made
so far. The "near" side is the extreme price is closer to at the checkpoint. Baseline: the donor range's
minutes from the same clock time, scaled and attached to the real price at the checkpoint (same as the break
baseline). Page: `explorer/forming.html`. Checked by brute force on 3,000 random rows (NQ, GC): 0 mismatches.

Halfway through, actual vs baseline (all years):

| | NQ 15m | NQ 1h | ES 15m | ES 1h | GC 1h | NQ RTH | NQ daily |
|---|---|---|---|---|---|---|---|
| Near side extends | 61.3 (63.4) | 65.7 (66.2) | 55.2 (63.4) | 62.6 (66.8) | 63.3 (65.2) | 62.7 (59.9) | 84.8 (84.0) |
| Far side extends | 19.2 (24.1) | 24.2 (28.0) | 17.3 (24.8) | 23.4 (28.4) | 22.9 (27.5) | 14.1 (16.8) | 57.7 (54.5) |
| Both sides extend | 4.8 (11.7) | 9.0 (15.3) | 3.3 (12.5) | 7.8 (15.8) | 7.2 (13.2) | 3.8 (6.6) | 43.5 (42.3) |
| Final / partial width, p90 | 2.0 (2.5) | 2.3 (2.9) | 2.0 (2.6) | 2.3 (2.9) | 2.2 (2.6) | 1.7 (1.9) | 4.3 (5.0) |

- **The far side is the one that underperforms.** On every intraday range (15m-4h, Asia, London, IB, RTH) and all
  three markets the far side extends 3-7 points less than the baseline, and both sides extending is about half the
  baseline on 15m-1h. At ¾ in, "both" is under 1% (baseline 4-5%). Big late expansions (p90 growth) are smaller too.
  The near side is close to the baseline on NQ; on ES and gold 15m-1h it is also 2-8 points lower.
- **"Already complete" depends on how far in you are.** At ¼ in fewer ranges are already done than the baseline
  (NQ 1h 5.6% vs 9.0%); at ¾ in more are (+4 to +13; ES 15m 53.0% vs 39.7%). Daily NQ / ES are below the baseline.
- **Range so far vs normal is the strongest context** (part_rel, halfway). Small partial ranges (< 0.5x the recent
  median width) finish without extending more than the baseline (+4 to +16) and the far side is well below it (−11
  to −30). Large partial ranges (≥ 1.5x) are less often finished (−16 to −27), the far side extends a little more
  (+4 to +6) and the close ends beyond the near side more (+4 to +8). On NQ and ES daily ranges a large first half
  has the far side +12 to +24 over the baseline; gold doesn't.
- **Position, which extreme came first, direction from the open and the previous candle** mostly carry the same
  uniform far-side gap (−3 to −8) with little extra. On NQ / ES RTH, price at the low or in the lower third at the
  checkpoint: complete −6 to −10.
- **When the final high and low are set.** Shares by fifth of the range (high / low): NQ 1h 34 / 37% in the first
  fifth, 24 / 22% in the last, about 13-15% in each middle fifth; 15m and ES / GC are the same shape. That's the
  U-shape a random walk also gives, so the shape alone is not an effect. RTH lows: 50% (NQ) / 46% (ES) in the first
  fifth. Daily NQ / ES: only 14-15% of highs in the first fifth and 68-71% in the last two, which hold the RTH
  session. The 1h 09:00 slot is the RTH open: both extremes set by 09:30 only 0.1% of the time, and the range grows a
  median 3.0x from halfway.

---

## Caveats

- These are descriptive statistics on overlapping events. Intraday ranges in the same session aren't independent,
  so the standard errors are clustered by session.
- About 60% of context effects of 3+ points beyond geometry point the same way in both periods with ≥ 80% year
  agreement. Size vs normal, size vs implied move, time of day and day's range used are the stable ones.
- The baseline pairs ranges within the same calendar year and slot. It controls for volatility level and geometry,
  not for news-day clustering at specific dates.
- Stage-4 importance: read "beyond geometry" together with "raw" and "hold". A high beyond score with a
  small raw spread means the baseline moves, not the real data. For break-time volatility variables use the
  pairwise grid with range size.
- "Width" is the range's own size. To read in points, multiply by the recent median width shown in the explorer.
- GC "RTH" is COMEX hours. VIX is used as the regime index for all three (VXN for NQ's implied move).
