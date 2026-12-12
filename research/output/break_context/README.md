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
| 2. Summaries | `summarise.py` | `summary_<sym>.csv.gz`: every measure × context bucket × horizon × break definition × period, actual and baseline |
| 3. Explorer data | `export_explorer.py` | `explorer/data/*.json` |

```bash
python3 research/scripts/build_15y.py                    # if futures_1min_15y.parquet is missing
python3 research/ranges/break_context/build.py           # ~1 min
python3 research/ranges/break_context/summarise.py       # ~15 min
python3 research/ranges/break_context/export_explorer.py
```

**Ranges:** daily (18:00-17:00 ET), Asia (18-02), London (02-08), overnight (18:00 → RTH open), RTH (GC: COMEX
08:20-13:30), plus 4h, 1h, 30m and 15m clock bars. Valid Mon-Fri sessions only, same rules as the range study.

**Look forward:**
- 1×, 2× and 4× the range length, in CME trading minutes (weekends and the 17:00 break skipped). 15m-4h ranges
  never look past their own session.
- Natural end points: session end (15m-4h, Asia, London, overnight), RTH open (Asia, London), 11:00 (overnight),
  next RTH close (RTH) and end of week (daily).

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

**Context:** all known when the range closes.
- size vs recent normal, and size vs implied move
- prior-day VIX, and realised-volatility quintile
- previous range vs its normal
- overnight range vs normal (ranges from the RTH open on)
- day's range used so far, vs the 20-day median daily range
- time of day, weekday
- close position (thirds), range candle direction
- close vs the prior-day range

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
