# Volatility study: notes for each slide

Same text as the slides, for thread or write-up use.

## 1. Volatility indicators and index futures

**Research question.** Whether widely followed 'fear gauge' readings - VIX relative to VIX3M, SkewDex, TailDex, market breadth - carry information about the subsequent direction or magnitude of NQ and ES futures.

**Data.** NQ futures 2010-2026 and ES 2011-2026 at one-minute resolution; Cboe VIX family indexes (2009 on); Nations SkewDex, TailDex and VolDex (2013 on); S&P 500 breadth (2017 on); every VIX futures contract since 2004.

**Methodology**

- Each reading was taken at the daily close, with positions assumed at the futures close the same day; no information from later periods enters any result.
- All results are measured against an unconditional baseline. NQ rose in roughly two of every three months, so a 65% positive rate is meaningful only relative to that baseline.
- Rules were specified before testing. Patterns identified in 2010-2022 were evaluated on 2023-2026, a period not used in their construction.
- Futures contract rolls were adjusted out, so multi-day returns reflect actual price changes.

**Key findings**

- Volatility readings indicate the likely magnitude of movement far more reliably than its direction.
- None predicts the following day's direction.
- A small number carry an edge over one to four weeks (slides 3-4).
- Stress alters the intraday profile: wider ranges, later extremes and more two-sided IB sessions (slides 5-11).

## 2. Definitions

- **VIX**: The options market's estimate of S&P 500 volatility over the next 30 days, annualised. Divided by 16 it approximates the daily move: VIX 16 = about 1% a day.
- **VIX9D / VIX3M**: The same estimate over the next 9 days and the next 3 months.
- **VIX/VIX3M**: Near-term relative to longer-term implied volatility. Normally below 1; at or above 1 the curve is 'inverted', indicating greater concern about the present than the future.
- **VXN**: The VIX equivalent for the Nasdaq-100, the index underlying NQ.
- **VolDex (VOLI)**: Implied volatility of at-the-money SPY options: a measure of volatility excluding the premium for crash protection.
- **SkewDex (SDEX)**: The price of standard downside protection (puts about one standard move below the market). SkewDex/VIX below 2 indicates protection is cheap relative to fear, typical of panic extremes.
- **TailDex (TDEX)**: The price of crash protection (puts three standard moves below). A high TailDex/SkewDex indicates crowded crash hedging.
- **S5FD**: Share of S&P 500 stocks above their 5-day average. <= 10 = washout; a rise from <= 25 to >= 90 within 10 days = thrust.
- **Warning lights**: Six of the readings above, each active or inactive. 0-1 active = calm; 2 or more = stressed.
- **Expected move (sigma)**: The daily move implied by a volatility index: index / 16, in %. Measuring ranges and gaps in sigma makes different years comparable.
- **Initial balance (IB)**: The range of the first hour of the regular session, 09:30-10:30 ET.
- **VX1, VX2; contango**: The front and second VIX futures. Contango: futures above spot VIX (the normal state). Backwardation: spot above futures (stress).

## 3. NQ forward returns by fear-gauge signal

![NQ forward returns by fear-gauge signal](03_signal_scorecard.png)

**Method.** Fifteen fear-gauge readings were evaluated. For each, the average NQ return over the following 5 and 20 trading days was compared with the average return of all days. Dots show the difference; bars show the 90% confidence range.

**Rationale.** VIX spikes and curve inversions are widely treated as buy or sell signals. Their value can only be judged against an ordinary day's return.

**Findings.** Most readings were indistinguishable from an ordinary day. Four stood out: SkewDex/VIX below 2 (+2.8% over 5 days); VIX/VIX3M and TailDex/SkewDex falling back below their thresholds (+1.6% to +2.1% over 20 days); and VXN/VIX at or above 1.37 (-2.2% over 20 days).

**Application.** These readings are context for swing horizons of days to weeks, not intraday entry signals; none predicted the next day's direction. They are best used to weight directional bias, e.g. caution on NQ longs during tech stress.

## 4. NQ path after the four distinctive signals

![NQ path after the four distinctive signals](04_paths_after_signals.png)

**Method.** The average day-by-day NQ path following the four distinctive signals is compared with the average path from all days (light grey).

**Rationale.** A 20-day average conceals the route taken; a signal that first declines 5% is difficult to hold in practice.

**Findings.** Following capitulation, NQ rose sharply in the first week and averaged +6.1% after 20 days, versus +1.4% for all days. The sample is small (14 cases), the median interim drawdown was about 2.5%, and the February 2020 case fell 20% first. The curve signals advanced steadily; tech stress drifted lower.

**Application.** The effects accrue over weeks and do not hold in every case. Position size should reflect the interim drawdown rather than the average outcome.

## 5. Range and return by warning-light count

![Range and return by warning-light count](05_stress_count.png)

**Method.** Six warning lights were recorded daily: VIX/VIX3M >= 1, VIX9D/VIX > 1, SkewDex/VIX < 3, TailDex/SkewDex >= 0.29, VXN/VIX >= 1.37 and VolDex IV percentile >= 90. Days are grouped by the number active at the close.

**Rationale.** A single count summarises the prevailing regime and the likely scale of the next day's movement.

**Findings.** The next-day range increases from 1.3% with no lights active to 4.6% with five or six. Average 20-day returns were also higher in high-stress regimes, accompanied by substantially larger swings in both directions.

**Application.** The count is primarily a risk input. With three or more lights active, equal dollar risk implies fewer contracts and wider stops, and daily loss limits are reached sooner.

## 6. Realised versus VIX-implied range under stress

![Realised versus VIX-implied range under stress](06_bigger_moves_in_stress.png)

**Method.** The next-day NQ range is expressed as a multiple of the range implied by VIX (VIX / 16 = expected daily move in %), with each warning light active versus inactive.

**Rationale.** Expected-move tools generally assume that VIX already reflects prevailing stress. Where it does not, stops and targets derived from it are too narrow on the most volatile days.

**Findings.** With the curve inverted, implied volatility elevated, breadth washed out or tech under stress, NQ moved 20-26% more than VIX implied. Crowded crash hedging and breadth thrusts showed little effect.

**Application.** In these conditions, stops and targets warrant widening by roughly 20-25%, or position size reducing to hold dollar risk constant. Moves that appear extended by normal standards may be typical of the regime.

## 7. Expected-move zone hit rates by index

![Expected-move zone hit rates by index](07_expected_move_zones.png)

**Method.** Expected-move zones were constructed as in many TradingView scripts: prior close +/- k x (volatility index / sqrt 365). The share of sessions reaching each zone, per side, was measured for different volatility indexes.

**Rationale.** A level is informative only when its hit rate is known. Applying an S&P-based index to the Nasdaq alters those rates.

**Findings.** The 1x zone built from VolDex (an S&P measure) was reached in 43% of NQ sessions per side, against 30% for ES. Built from VXN (the Nasdaq-100 VIX), NQ recorded 27%, in line with ES. Classic zones are also reached far more often in stressed regimes; the updated indicator therefore scales them by VIX/VIX3M.

**Application.** For NQ, expected-move levels are better derived from VXN. As a guide, a 1x zone is reached in roughly one session in three to four per side, and a 1.5x zone in one in eight to ten.

## 8. Timing of the session high and low

![Timing of the session high and low](08_high_low_timing.png)

**Method.** For each regular session (09:30-16:00 ET), the 30-minute window containing the high and the low was recorded, separately for calm days (0-1 warning lights) and stressed days (2+).

**Rationale.** The typical timing of extremes informs when a move is better faded and when a position is better held.

**Findings.** The opening half hour is the most frequent window for either extreme, followed by the final half hour. On stressed days the close gains importance: lows in the final 30 minutes rise from 12% to 18% of sessions, highs from 20% to 24%.

**Application.** In stressed regimes the day's range should not be assumed complete by midday, as late breaks are more frequent. In calm regimes the open frequently marks one extreme.

## 9. IB outcomes by IB size and regime

![IB outcomes by IB size and regime](09_ib_size_and_stress.png)

**Method.** The initial balance (IB) is the first hour's range, 09:30-10:30 ET. Its size was measured against the day's expected move (small < 0.45 sigma, large > 0.62 sigma), and two outcomes recorded: both IB extremes taken, and the first break extending a further 1x IB.

**Rationale.** IB traders choose between fading the extremes and trading the breakout. Whether an IB is small depends on volatility rather than a fixed point value.

**Findings.** Small IBs on stressed days saw both sides taken in 47% of sessions and the first break extend 1x in 49%. Large IBs on calm days: 9% and 13%.

**Application.** A small IB in a high-volatility regime points to expansion, favouring room for breakouts. A large IB on a calm day frequently marks the day's range, favouring fades of the extremes and earlier profit-taking.

## 10. Extension of the first IB break

![Extension of the first IB break](10_ib_extension_ladder.png)

**Method.** Following the first break of the IB, the furthest extension beyond it was measured in multiples of the IB range. Bars show 2010-2022; dots show 2023-2026, a period not used in constructing the analysis.

**Rationale.** Expressing targets as probabilities replaces guesswork, and the later period tests whether those probabilities persisted.

**Findings.** On calm days the first break reached 0.5x the IB in about 52% of sessions, 1x in 23%, 1.5x in 10% and 2x in 4%. Stressed days extended further: 60%, 29%, 15% and 7%. Recent years are consistent. Only 52% of first breaks remained beyond the IB at the close.

**Application.** Partial profits near 0.5x are supported by the data. A full 1x extension is roughly a one-in-four outcome on calm days, favouring trailing stops over fixed targets. A breakout should not be assumed to hold into the close.

## 11. Gap-fill rates by gap size

![Gap-fill rates by gap size](11_gap_fill.png)

**Method.** The gap is defined as the 09:30 open relative to the prior 16:00 close, and is filled if price trades back to that close during the session. Gap size was measured in expected moves (sigma), for calm and stressed days.

**Rationale.** Gap fills are a common setup, yet their probability depends largely on gap size relative to normal daily movement.

**Findings.** Gaps under 0.1 sigma filled in 91-98% of sessions; gaps of 0.25-0.5 sigma in about half; gaps over 1 sigma in only 15-25%. On stressed days, gap-downs filled more often at every size.

**Application.** Gaps are best assessed in expected moves: gap % / (VXN / 16). For small gaps a fill is the base case; for large gaps a fill should not be assumed, as trend days are more likely.

## 12. VIX futures: roll effect and curve reversals

![VIX futures: roll effect and curve reversals](12_vix_futures_curve.png)

**Method.** Daily settlement prices of every VIX futures contract since 2004 were used to reconstruct a VXX-style long-VIX-futures index. The roll effect was separated from changes in VIX itself, and curve reversals were tested against NQ.

**Rationale.** The futures curve explains why long-VIX products lose value most of the time, and its reversals indicate when stress is building or fading.

**Findings.** The curve was in contango (futures above spot) on 70% of days. In steep contango the roll alone cost a long-VIX position about 12% per month; in backwardation it contributed about 13% per month with VIX unchanged, although VIX typically declined from such levels. Of the reversal signals, only VIX/VIX3M carried a measurable edge for NQ.

**Application.** Backwardation identifies a stress regime with wider expected ranges. For timing, VIX/VIX3M returning below 1 is more informative than the initial inversion.
