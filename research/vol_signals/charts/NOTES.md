# Volatility study: plain-English notes for each slide

Same text as the slides, for the thread or a write-up.

## 1. What we tested

**The Question.** Traders watch 'fear gauge' readings: VIX against VIX3M, SkewDex, TailDex, breadth. Do they actually tell you where NQ and ES go next, or how far they move?

**The Data.** NQ futures 2010–2026 and ES 2011–2026 at one-minute detail · VIX family indexes from Cboe (2009 on) · Nations SkewDex, TailDex and VolDex (2013 on) · S&P 500 breadth (2017 on) · every VIX futures contract since 2004.

**How We Tested**

- Each reading was taken at the day's close and the trade assumed at the futures close that day, so nothing uses information from the future.
- Every result is compared with an ordinary day. NQ rises in roughly two of every three months anyway, so 'up 65% of the time' only means something against that baseline.
- Rules were fixed before testing. Patterns found in 2010–2022 were then checked on 2023–2026, data that was never used to find them.
- Futures contract rolls were stitched out, so multi-day returns are real.

**What We Found**

- Fear readings tell you HOW FAR the market is likely to move far better than WHICH WAY.
- None of them predicts tomorrow's direction.
- A handful carry an edge over the next 1–4 weeks (slides 3–4).
- Stress changes the shape of the day: bigger ranges, later highs and lows, more two-sided IB days (slides 5–11).

## 2. The terms

- **VIX**: The options market's estimate of how much the S&P 500 will swing over the next 30 days, as a yearly %. Divide by 16 for a rough daily move: VIX 16 ≈ 1% a day.
- **VIX9D / VIX3M**: The same estimate over the next 9 days and the next 3 months.
- **VIX/VIX3M**: Near-term fear versus longer-term fear. Normally below 1. At 1 or above the curve is 'inverted': the market is more worried about now than later.
- **VXN**: The VIX of the Nasdaq-100, the index behind NQ.
- **VolDex (VOLI)**: Implied volatility of at-the-money SPY options: a cleaner VIX that leaves out the extra cost of crash protection.
- **SkewDex (SDEX)**: The price of normal downside protection (puts about one standard move below the market). SkewDex/VIX under 2 means protection is cheap relative to fear: typical of panic peaks.
- **TailDex (TDEX)**: The price of crash protection (puts three standard moves below). TailDex/SkewDex high means crash hedges are crowded.
- **S5FD**: Share of S&P 500 stocks above their 5-day average. ≤ 10 = washout; a jump from ≤ 25 to ≥ 90 = thrust.
- **Warning lights**: Six of the readings above, each on or off. 0–1 on = calm, 2 or more = stressed.
- **Expected move (σ)**: The day's typical move implied by a vol index: index ÷ 16 in %. Measuring ranges and gaps in σ makes 2012 and 2025 comparable.
- **Initial balance (IB)**: The range of the first hour of the regular session, 09:30–10:30 ET.
- **VX1, VX2 · contango**: The front and second VIX futures. Contango: futures priced above spot VIX (normal). Backwardation: spot above futures (stress).

## 3. Which signals moved NQ

![Which signals moved NQ](03_signal_scorecard.png)

**What we looked at.** 15 readings from the fear gauge. For each one: NQ's average return over the next 5 and 20 trading days after it appeared, minus the average return of all days. Each dot is that difference; the bar is the range it plausibly lies in (90%).

**Why it matters.** Plenty of traders treat a VIX spike or an inverted curve as a buy or sell signal. This checks whether that ever worked once you compare it with an ordinary day.

**What we found.** Most readings (grey) did no better than a random day. Four stood out: SkewDex/VIX below 2 (+2.8% in 5 days), VIX/VIX3M and TailDex/SkewDex falling back below their lines (+1.6% to +2.1% over 20 days), and VXN/VIX at 1.37 or higher (−2.2% over 20 days).

**How to use it.** These are swing context for days to weeks, not day-trade entries. None of them predicts tomorrow's direction. Use them to lean your bias: less keen to press shorts after capitulation, more careful with NQ longs while tech stress is on.

## 4. Paths after the clearest signals

![Paths after the clearest signals](04_paths_after_signals.png)

**What we looked at.** The day-by-day average path of NQ after the four signals that stood out, against the average path from any day (grey dashed line).

**Why it matters.** A 20-day average hides the journey. A signal that drops 5% before it pays is hard to hold, and the path shows how the edge actually arrives.

**What we found.** After capitulation NQ ran up fast in the first week and was +6.1% after 20 days, against +1.4% normally. But that is only 14 cases, the typical dip along the way was about 2.5%, and Feb 2020 fell 20% first. The curve signals ground higher steadily; tech stress drifted lower.

**How to use it.** These edges build over weeks and can fail. If you swing them, size for the drawdown, not the average, and don't expect every case to work.

## 5. Warning-light count

![Warning-light count](05_stress_count.png)

**What we looked at.** Six warning lights from the gauge, counted every day: VIX/VIX3M ≥ 1, VIX9D/VIX > 1, SkewDex/VIX < 3, TailDex/SkewDex ≥ 0.29, VXN/VIX ≥ 1.37 and VolDex IV percentile ≥ 90. Days are grouped by how many were on at the close.

**Why it matters.** One number that says what kind of market you are in, and how hard it is likely to swing tomorrow.

**What we found.** The next day's range climbs from 1.3% with no lights on to 4.6% with five or six. Average 20-day returns were higher on high-stress days too, but with much bigger swings in both directions.

**How to use it.** Risk first. With 3+ lights on, the same dollar risk means fewer contracts and wider stops, and a daily loss limit gets hit much faster. A higher average return is not an easy trade.

## 6. Bigger moves than VIX implies

![Bigger moves than VIX implies](06_bigger_moves_in_stress.png)

**What we looked at.** NQ's next-day range divided by the range VIX itself predicts (VIX ÷ 16 ≈ the expected daily move in %), with each warning light on versus off.

**Why it matters.** Most expected-move tools assume VIX already prices in the stress. If it doesn't, stops and targets built on it are too tight on exactly the days that hurt.

**What we found.** With the curve inverted, IV high, breadth washed out or tech under stress, NQ moved 20–26% more than VIX implied. Crowded crash hedges and breadth thrusts made little difference.

**How to use it.** On these days, widen stops and targets by about a fifth to a quarter, or cut size so your dollar risk stays the same. A move that looks stretched by normal standards may be ordinary in this regime.

## 7. Expected-move zones

![Expected-move zones](07_expected_move_zones.png)

**What we looked at.** Expected-move zones as many TradingView scripts draw them: prior close ± k × (vol index ÷ √365). We counted how often each session reached each zone, per side, using different vol indexes.

**Why it matters.** A level only helps if you know how often price gets there. Using an S&P vol index on the Nasdaq can quietly change those odds.

**What we found.** The same 1× zone built from VolDex (an S&P measure) was hit on 43% of NQ sessions per side, but 30% on ES. Built from VXN (the Nasdaq's VIX), NQ came in at 27%, in line with ES. Classic zones are also hit far more on stressed days, so our updated indicator scales them by VIX/VIX3M.

**How to use it.** On NQ, build expected-move levels from VXN. Know the odds: a 1× zone is touched in roughly 1 session in 3 or 4 per side, a 1.5× zone in about 1 in 8 to 10.

## 8. When the high and low print

![When the high and low print](08_high_low_timing.png)

**What we looked at.** Which 30-minute window of the regular session (09:30–16:00 ET) set the day's high and low, split into calm days (0–1 warning lights) and stressed days (2+).

**Why it matters.** Knowing when extremes usually print helps you decide when to fade a move and when to let a trade run.

**What we found.** The opening half hour is the most common time for the high or low either way, and the last half hour is next. On stressed days the close matters more: lows set in the final 30 minutes rise from 12% to 18% of sessions, highs from 20% to 24%.

**How to use it.** On stress days, don't assume the range is set by lunchtime; late breaks are more common. On calm days the open often marks one end of the day.

## 9. IB size and stress

![IB size and stress](09_ib_size_and_stress.png)

**What we looked at.** The initial balance (IB) is the first hour's range, 09:30–10:30 ET. We sized it against the day's expected move (small < 0.45σ, large > 0.62σ), then asked: how often do both the IB high and low get taken, and how often does the first break run another full IB?

**Why it matters.** IB traders choose between fading the edges and trading the breakout. Whether an IB is 'small' depends on volatility, not on a fixed number of points.

**What we found.** A small IB on a stressed day saw both sides taken 47% of the time and the first break run 1× the IB 49% of the time. A large IB on a calm day: 9% and 13%.

**How to use it.** Small IB in a high-vol regime: expect expansion and give breakouts room. Large IB on a calm day: the range is often set, edge fades work more often, take profits sooner.

## 10. IB extension ladder

![IB extension ladder](10_ib_extension_ladder.png)

**What we looked at.** Once price first breaks out of the IB, how far beyond it does it travel, in multiples of the IB's own range? Bars are 2010–2022; dots are 2023–2026, data never used to build anything.

**Why it matters.** It turns profit targets into odds instead of guesses, and it shows whether those odds held up recently.

**What we found.** Calm days: the first break reaches 0.5× the IB about 52% of the time, 1× 23%, 1.5× 10%, 2× 4%. Stressed days run further: 60%, 29%, 15%, 7%. Recent years match. Only 52% of first breaks are still beyond the IB at the close.

**How to use it.** Take partials near 0.5×. A full 1× is roughly a 1-in-4 shot on calm days, so trail runners rather than holding for it. Don't assume a breakout holds into the close.

## 11. Gap fills

![Gap fills](11_gap_fill.png)

**What we looked at.** The gap is the 09:30 open versus the prior 16:00 close. A gap fills if price trades back to that close during the session. We measured gap size in expected moves and split calm from stressed days.

**Why it matters.** Gap fills are a popular setup, but the odds depend almost entirely on how big the gap is relative to the day's normal movement.

**What we found.** Tiny gaps (under 0.1σ) filled 91–98% of the time. Gaps of 0.25–0.5σ filled about half the time, gaps over 1σ only 15–25%. On stressed days gap-downs filled more often at every size.

**How to use it.** Convert the gap into expected moves: gap % ÷ (VXN ÷ 16). Small gaps: the fill is the base case. Big gaps: don't assume a fill; trend days are more likely.

## 12. VIX futures curve

![VIX futures curve](12_vix_futures_curve.png)

**What we looked at.** The daily price of every VIX futures contract since 2004. We rebuilt a VXX-style long-VIX-futures index, separated the roll from moves in VIX itself, and tested curve flips on NQ.

**Why it matters.** The futures curve explains why long-VIX products lose money most of the time, and its flips mark when stress is building or fading.

**What we found.** Normal contango (futures above spot) on 70% of days. In steep contango the roll alone cost a long-VIX position about 12% a month; in backwardation it paid about 13% a month if VIX held still, but VIX usually fell from there. Of the flip-backs, only VIX/VIX3M carried a real edge for NQ.

**How to use it.** Backwardation means a stress regime: expect bigger ranges. For timing, watch VIX/VIX3M dropping back below 1, not the moment it inverts.
