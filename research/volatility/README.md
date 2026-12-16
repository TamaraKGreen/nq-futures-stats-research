# Volatility signals → NQ / ES (the "fear gauge" chart)

> **Price files:** `vol_signals/daily_futures.parquet`, `vol_signals/nt_daily_topup.csv` and the session / StatMap
> price files in `vol_signals/results/` aren't in this repo. They're in the private data repo under `derived/`
> (see the main README, "Getting the data"), or rebuild them with the scripts below.

Does the fear-gauge chart (VIX term structure, Nations SkewDex/TailDex/VolDex, VXN, breadth) tell us anything
about **where NQ and ES go next** (direction, 1-20 days) and **how far they move** (next-day range)?

Parts: **1. direction and swing horizons** (NQ, ES), **2. move size** (including a test of the
`Expected Volatility` Pine script's zones), **3. intraday NQ by condition** and **4. the VIX futures curve**. Plus a check of fixed chart lines
against rolling percentiles.

```bash
python3 research/scripts/build_15y.py          # if futures_1min_15y.parquet is missing
python3 "research/volatility/vol_signals/build_daily.py"    # roll-adjusted daily NQ/ES -> daily_futures.parquet, rolls.csv
python3 "research/volatility/vol_signals/study.py"          # parts 1-2 -> results/*.csv
python3 "research/volatility/vol_signals/intraday.py"       # part 3   -> results/intraday_*.csv
python3 "research/volatility/vol_signals/ib.py"             # IB deep-dive -> results/ib_*.csv
python3 "research/volatility/vol_signals/charts.py"         # 12 explained slides -> charts/*.png + charts/NOTES.md
python3 "research/volatility/vol_signals/vx_curve.py"       # VIX futures curve -> results/vx_*.csv
```

## Folder layout

| Path | What |
|---|---|
| `README.md` | This write-up: method, every result, caveats |
| `data/vol_indexes/` | Daily VIX family, VolDex/SkewDex/TailDex, breadth and SPX closes (see its README) |
| `data/vix_futures/` | Daily settlement of every monthly VIX future since 2004, plus `build_vx.py` |
| `vol_signals/` | Analysis code (`build_daily.py`, `signals.py`, `study.py`, `intraday.py`, `ib.py`, `vx_curve.py`, `charts.py`), roll-adjusted daily futures, `results/` (all output tables) and `charts/` (12 slides + `NOTES.md`) |
| `spx_sequence/` | SPX after the -2.5/+2.5/-5/+5 weekly sequence (Nov 2026 X competition table) |

The Pine Script indicators built from this study (Volatility Dashboard, Expected Volatility, IB Volatility Regime)
are in the Pinescript-indicators- repo, folder `Volatility and options`.

Run everything from the repo root. The 1-minute futures data comes from the repo's existing `research/` loaders.

## Data and method

| | |
|---|---|
| Futures | NQ 2010-06 → 2026-11-27, ES 2011-12 → 2026-11-27. Daily bars = CME session (18:00-17:00 New York) from the 1-minute data; ES Aug-Nov 2026 and NQ Nov 25-27 from NinjaTrader daily bars (`nt_daily_topup.csv`, identical to the 1-minute data on the overlap days). NYSE trading days only. |
| Roll adjustment | **Ratio back-adjusted**: earlier prices are scaled up by new/old at each quarterly roll, so % returns are exact and the latest contract keeps real prices. See `build_daily.py` for how each roll was found; `rolls.csv` lists all 126 with their gaps. Checks: NQ gaps match `roll_table.csv` to within ~5 points in 2020-2024 (one 27-point miss, Fed day Dec 2024); the last three ES estimates are within 1.5 points of the actual contract spreads from NinjaTrader. After adjustment, roll days look like normal days (mean return within noise, ES-NQ correlation 0.95). |
| Indexes | `research/volatility/data/vol_indexes/`, NYSE days only (Cboe's holiday VIX rows dropped). VOLI/SDEX/TDEX from 2013-06, S5FD/NDFD from 2017. |
| Timing | Signal on day *t* uses the index closes of *t* (~16:00-16:15). **Entry = futures session close of *t* (17:00)**, so no look-ahead. Forward *h*-day return = close[*t*+*h*] / close[*t*] − 1. |
| Episodes | A signal fires when its state switches on after ≥ 5 days off ("switch-off" signals: after ≥ 2 days on), so one stress episode counts once. |
| Baseline | Every result is compared with **all days** in the same period (markets drift up: NQ is up 5 days later ~59% of the time, 20 days later ~66%). "Excess" = signal mean − all-days mean. |
| Samples | **dev** = to 2022-12-31, **oot** = 2023-01-01 on. Chart thresholds were not fitted here; quintile edges are fitted on dev and applied unchanged to oot. |
| Confidence | 90% bootstrap interval of the mean excess (resampling episodes). |

### Signal definitions

Thresholds printed on the chart are used as-is. **ASSUMED** ones are my reading of a chart label; send the
fear-gauge Pine code to replace them with the exact rules.

| Signal | Fires when | Source |
|---|---|---|
| `term_inverted` / `term_normalises` | VIX/VIX3M rises to ≥ 1 / falls back below 1 | chart |
| `near_stress`, `day_stress` | VIX9D/VIX, VIX1D/VIX rise above 1 | chart |
| `back_inverted` | VIX3M/VIX6M ≥ 1 | ASSUMED threshold |
| `skew_capitulation` / `skew_recovers` | SDEX/VIX falls below 2 / back above 2 | chart |
| `skew_stress` | SDEX/VIX < 3 | ASSUMED (chart: "STRESS" at 2.66) |
| `tail_crowded` / `tail_uncrowds` | TDEX/SDEX rises to ≥ 0.29 / falls back below | chart |
| `tech_stress` | VXN/VIX ≥ 1.37 | chart |
| `iv_high` | VOLI IV percentile (252 days) ≥ 90 | ASSUMED (chart: "IV HIGH" at 90%) |
| `vix_spike` | VIX 30-day z-score ≥ 2 | ASSUMED |
| `breadth_washout` | S5FD ≤ 10 | ASSUMED |
| `breadth_thrust` | S5FD ≥ 90 within 10 days of ≤ 25 | ASSUMED (chart: "THRUST" at 95) |
| `stress_count` | number of: term_inverted, near_stress, skew_stress, tail_crowded, tech_stress, iv_high | composite |

## Results

### 1. Direction and swing horizons (`results/events.csv`, `results/quintiles.csv`)

Excess return vs all days, full sample (episodes; 90% interval). **Bold** = interval excludes zero **and** the
sign is the same in dev and oot.

| Signal | NQ 5d | NQ 20d | ES 5d | ES 20d | Read |
|---|---|---|---|---|---|
| `skew_capitulation` (n=14) | **+2.8%** (1.5, 4.1) | **+4.7%** (1.2, 8.1) | **+2.3%** | **+3.8%** | Strongest bullish signal. 12 of 14 up after 5 days. Only 14 episodes (3 since 2023), and it failed badly once (2020-02-27: −20% drawdown before the bottom). |
| `term_normalises` (n=47) | +0.7% | **+1.7%** (0.4, 2.8) | +0.4% | **+1.9%** (1.1, 2.9) | VIX/VIX3M dropping back below 1 is a good 20-day long signal; 80% of ES cases up. |
| `tail_uncrowds` (n=53) | +0.5% | **+2.1%** (0.6, 3.6) | +0.6% | **+1.9%** (0.7, 3.3) | When crash-hedge demand fades, the next month is strong. |
| `tail_crowded` (n=42) | **+1.1%** (0.5, 1.8) | +0.2% | **+0.8%** (0.2, 1.4) | +0.4% | Crowded tail hedges → a short-term bounce, no edge by 20 days. |
| `back_inverted` (n=38) | **+1.3%** (0.5, 2.1) | +0.1% | **+0.9%** (0.2, 1.5) | +0.1% | Same pattern: 5-day bounce, gone by 20 days. |
| `tech_stress` (n=26) | +0.2% | **−2.2%** (−4.1, −0.5) | 0.0% | **−1.7%** (−3.1, −0.4) | The one consistent **bearish** signal: when VXN is ≥ 1.37× VIX, the next month underperforms in both samples. |
| `iv_high` (n=36) | −0.5% | −1.3% (−3.0, +0.2) | −0.6% | −1.3% (−3.2, +0.3) | Leans bearish; not significant. |
| `term_inverted` (n=61) | +0.6% | +0.3% | +0.6% | +0.7% | The inversion itself: small positive, not significant. The edge is in the *normalisation*. |
| `breadth_washout`, `breadth_thrust`, `near_stress`, `day_stress`, `skew_stress`, `vix_spike`, `skew_recovers` | | | | | No reliable edge, or the sign flips between dev and oot. |

**By level (quintiles, NQ):** the higher the fear, the higher the average forward return, but with much larger
swings. Top VIX quintile (≥ 24.6): +3.1% (dev) / +7.6% (oot) over 20 days vs ~+1% in the middle. The same holds
for VIX/VIX3M, SDEX/VIX, VOLI IV percentile and `stress_count`. At 5 flags (where the chart was on Nov 27), the
average 20-day NQ return was +5.1% (dev, n=46) / +8.2% (oot, n=30), with realised volatility of 42-48%.
High VXN/VIX is the exception: the top quintile has the *worst* 20-day returns in both samples.

### 2. Move size (`results/implied_vs_actual.csv`, `results/ev_zones.csv`, `results/regime_moves.csv`)

**Move size is far more predictable than direction.** Correlation of the implied daily move with the next day's
range is 0.6-0.8 (it is 0.4-0.6 even for the absolute close-to-close move), while the direction effects above
are modest and noisy.

**Which index fits which future** (σ = index / √252; for a well-calibrated index, |move| > 1σ about 32% of days):

| | VIX | VOLI | VXN |
|---|---|---|---|
| ES: days beyond 1σ | 18% (too wide) | **25%** (closest) | 11% (much too wide) |
| NQ: days beyond 1σ | 28-33% | 36-42% (too narrow on this test) | **22-25%**, realised/implied ≈ 0.97 (best) |

**Expected Volatility Pine script** (anchor = prior close, zones at k × V/√365 and k × V/16, window 18:00-15:59).
Share of sessions that reach each zone, per side, full sample:

| Zone | NQ with VOLI | NQ with VXN | ES with VOLI | ES with VIX |
|---|---|---|---|---|
| 0.5 × V/√365 | 66-71% | 55-58% | 59-61% | 52-54% |
| 1.0 × V/√365 | **42-43%** | 25-28% | **30-31%** | 23-25% |
| 1.0 × V/16 | 34-35% | 18-22% | 22-24% | 15-19% |
| 1.5 × V/√365 | 23-26% | 10-14% | 13-17% | 7-12% |
| Either side reaches 1.0 × V/√365 | 77% | 52% | 58% | 46% |

So **the same VOLI zones mean different odds on NQ than on ES**: the 1× zone is reached on 42-43% of NQ sessions
per side vs 30-31% on ES. Switching the script's input to **NASDAQ:VXN** (or CBOE:VXN) for NQ gives NQ zones the
same odds VOLI zones have on ES (25-28% at 1×). Downside zones are hit slightly more often than upside ones at
1.0-1.5σ (fatter left tail).

Which one is "right" depends on the yardstick. By the close-to-close test above, VOLI under-states NQ's daily moves
(36-42% of days beyond 1σ) and VXN fits best. But against a pure random walk at the index's own volatility (which
would reach the 1× zone on ~41% of sessions per side), NQ-with-VOLI is about on the line, and every other pairing
sits below it, because implied vol usually carries a premium and most days are quieter than the average day (fat
tails). So the robust, practical claim is the relative one: VXN makes NQ's zones comparable to ES's.

**Stress states add information beyond the level of VIX.** Next-day range in units of VIX-implied σ:

| State | ES off → on | NQ off → on |
|---|---|---|
| term_inverted | 1.13 → **1.62** | 1.47 → **1.84** |
| skew_capitulation | 1.15 → 1.62 | 1.53 → 1.82 |
| breadth_washout | 1.14 → 1.63 | 1.58 → 1.92 |
| iv_high | 1.11 → 1.57 | 1.51 → 1.89 |
| near_stress | 1.07 → 1.44 | 1.44 → 1.71 |
| tech_stress | 1.17 → 1.10 | 1.47 → **1.85** (NQ only) |

In these states, realised ranges run **~20-45% wider** than VIX alone implies. For stops, targets and zone widths,
scale the expected move up by roughly that much while the state is on.

### 3. Intraday NQ by condition (`results/intraday_*.csv`, `intraday.py`)

4,092 full NQ sessions, 2010-06 → 2026-11-24 (half-days excluded). The condition is read from the **previous**
day's index closes, so it is known before the session opens. Ranges are also measured in units of
σ = VXN / √252, NQ's implied one-day move.

| | Calm (0 flags) | 1 flag | 2 flags | 3+ flags |
|---|---|---|---|---|
| Sessions | 1,583 | 882 | 282 | 339 |
| RTH range | 1.07% (0.93σ) | 1.46% (1.03σ) | 2.07% (1.17σ) | **2.69% (1.31σ)** |
| Overnight range (18:00-09:29) | 0.73% | 1.01% | 1.49% | 2.08% |
| Initial balance (first hour) share of the day's range | 63% | 61% | 58% | 55% |
| IB broken on **both** sides | 20% | 20% | 29% | 32% |
| First-hour direction = day's direction | 72% | 72% | 65% | 66% |
| Low of day set in the last hour | 16% | 18% | 23% | 24% |
| High of day set in the first hour | 38% | 37% | 33% | 32% |

Held in both dev and oot:

- **Stressed days are bigger *and* messier.** RTH range runs 1.2-1.4σ in stress vs ~1.0σ calm (so VXN under-states
  the move, like VIX in part 2). Less of the range is made in the first hour, both sides of the IB get taken
  more often, and the first hour's direction is a weaker guide to the close.
- **Extremes move later.** In calm sessions the high or low is usually set in the first hour (29% / 35% in the
  09:30-10:00 bucket alone). In stress the last hour matters more: lows in the final hour rise from ~16% to
  22-28% in dev and 19-24% in oot (term inverted: 28% dev / 24% oot).
- **Breadth washout (S5FD ≤ 10) → gaps fill.** After a washout day, 78% of opening gaps fill in RTH (76% dev,
  83% oot) vs ~60% normally. Only 94 sessions, but the same in both samples.
- **Tech stress (VXN/VIX ≥ 1.37) → cleaner days.** Fewer two-sided IB breaks (16% vs 23%) and the first hour's
  direction holds more often (75% vs 70%). Range is normal.

Gap fills depend mostly on gap size, not the regime (`intraday_gap_fill.csv`): gaps under 0.1σ fill 91-98% of
the time, 0.25-0.5σ about half, over 1σ 15-25%. On stressed days, **gap-downs** fill more often at every size
(e.g. 0.75-1σ: 36% vs 23%); gap-ups don't change.

Direction within the day is noisy: no condition changes the share of up RTH sessions in a way that holds in both
samples. In high-fear states much of the average next-day gain comes **overnight** (e.g. 3+ flags: +0.24%
overnight vs +0.07% RTH; SDEX/VIX < 2: +0.63% vs +0.49%), but those averages rest on few, large days.

### 3b. Initial balance deep-dive (`results/ib_*.csv`, `ib.py`)

IB = 09:30-10:29. Its size is measured in implied one-day moves (IB range ÷ VXN-implied σ); terciles fitted on
dev: **small < 0.45σ, large > 0.62σ**. "Stressed" = 2+ chart flags the evening before.

**IB size is the strongest driver, and stress adds to it** (all held in dev and oot):

| | Both sides of IB taken | First break extends ≥ 1× IB | Median extension of first break | Close back inside IB |
|---|---|---|---|---|
| Calm, large IB | 9% | 13% | 0.4× | 48% |
| Calm, medium IB | 19% | 22% | 0.5× | 39% |
| Calm, small IB | 31% | 32% | 0.6× | 33% |
| Stressed, large IB | 24% | 19% | 0.5× | 34% |
| Stressed, medium IB | 30% | 28% | 0.7× | 26% |
| Stressed, small IB | **47%** | **49%** | **0.9×** | 27% |

By IB-size quintile alone, two-sided days fall steadily from 36% (smallest) to 11% (largest).

**Extension ladder** (how far the first-broken side runs beyond the IB, in IB multiples; dev / oot):

| Reaches | Calm | Stressed |
|---|---|---|
| 0.5× IB | 52% / 53% | 60% / 58% |
| 1.0× IB | 23% / 23% | 29% / 26% |
| 1.5× IB | 10% / 11% | 15% / 14% |
| 2.0× IB | 4% / 4% | 7% / 8% |

The calm numbers are almost identical across the two samples, so they make reliable target odds.

**Other IB facts:**

- 96% of sessions break the IB at some point; the first break is up 52% / down 44%.
- The first break goes **with the IB's own direction** (IB close vs open) 74% of the time, 80% for large IBs.
- **Timing:** 63% (calm) to 68% (stressed) of first breaks happen in the first 30 minutes after the IB (10:30-10:59).
- **A first break is a coin flip for the close:** the day closes beyond the first-broken side 52% of the time,
  in every condition and at every break time. The edge is in *how far* it runs, not whether it holds.
- **Tech stress → fewer two-sided days** (19% dev / 12% oot vs 24% / 22%).
- The stress effect on two-sided days is strongest in dev (3+ flags: 36% vs 20%) and smaller in oot (21% vs 21%
  for 3+, 32% vs 21% for exactly 2 flags), so for two-sidedness weight IB size over the flag count. The
  extension effect held in both samples.

### 4. VIX futures term structure (`vx_curve.py`, `results/vx_*.csv`)

Data: every monthly VIX future's daily settlement, 2004-03-26 → 2026-11-27 (`research/volatility/data/vix_futures/`). VX1 / VX2 =
front and second contract; CM30 = 30-day constant-maturity mix of the two. A synthetic long-VIX-futures index holds
CM30 and re-weights daily (the construction behind VXX); its yearly returns match VXX's known profile (2008 +133%,
2017 −72%, 2018 +64%), averaging **−46% a year, down in 18 of 23 years**.

**How normal is contango?** (share of days; episode lengths in trading days)

| State | Days | Episodes | Median length | Lasting ≥ 5 days | ≥ 20 days | Longest |
|---|---|---|---|---|---|---|
| VIX < VX1 < VX2 (full contango) | 70% | 420 | 4 | 47% | 14% | 104 |
| VX2 > VX1 | 83% | 164 | 5.5 | 54% | 32% | 273 |
| **VIX ≥ VX1** (spot above front) | **25%** | 453 | 2 | 16% | 1% | 68 |
| VX1 ≥ VX2 | 17% | 165 | 2 | 27% | 7% | 63 |
| **VIX/VIX3M ≥ 1** (2009 on) | **8%** | 104 | 2 | 15% | 2% | 43 |

Spot above the front future is not rare (a quarter of days, often by a little near expiry); VIX/VIX3M ≥ 1 is the
rare one. Most inversions are short: about half of VIX/VIX3M inversions last one day.

**Roll yield is real, but spot moves usually dominate.** Synthetic index, by the prior day's curve state. "Roll
effect" = the index return on a day VIX doesn't move (intercept of index return on VIX's % change):

| Prior-day state | Days | Avg index return / month | VIX change / day | Roll effect / month |
|---|---|---|---|---|
| Steep contango (VX2/VX1 > +5%) | 2,922 | −5.3% | +0.9% | **−12.1%** |
| Mild contango | 1,010 | −3.4% | +0.6% | −7.7% |
| Flat / inverted VX1-VX2 | 295 | −8.8% | +0.2% | −8.6% |
| Backwardation (VIX ≥ VX1) | 1,375 | −5.3% | −1.1% | **+12.9%** |

So long-vol does earn the roll in backwardation (+13% a month if VIX held still), but VIX usually falls from there,
and the index still loses on average. Short-vol collects ~12% a month of roll in steep contango and pays it back in
backwardation, as the thread says.

**Futures roll toward spot.** If VIX is unchanged, the 30-day future moves over the next month by: +2.5 pts when it
starts 6 pts below spot, +0.4 when 1 pt below, −0.6 when 2.6 above, −1.9 when 4.5 above (`vx_rolldown.csv`).
Convergence is partial within a month.

**Which flip-back is the signal?** NQ / ES excess 20-day return vs all days (90% range; dev / oot):

| Signal | NQ | ES |
|---|---|---|
| VIX/VIX3M back below 1 (n=47) | **+1.7%** (0.4, 2.8); +1.6 / +2.2 | **+1.9%** (1.1, 2.9); +2.0 / +1.6 |
| VIX/VX1 back below 1 (n=146) | +0.4% (−0.3, +1.0); +0.5 / −0.1 | +0.6% (0.0, 1.2); +0.8 / +0.1 |
| VX1/VX2 back below 1 (n=72) | −0.1% (−1.2, +1.0) | +0.3% (−0.6, +1.2) |
| VIX/VX1 rises to ≥ 1 (n=140) | −0.7% (−1.4, −0.1) | −0.5% (−1.1, +0.1) |

"Watch the flip back" holds best for **VIX/VIX3M**. The spot-vs-front version fires three times as often and is a
weak echo of it; the VX1/VX2 flip carries no edge. Spot rising above the front future leans mildly negative for the
next month.

### Fixed chart lines vs rolling percentiles (`results/events.csv`, signals ending `_pct`)

Because SDEX/VIX and VXN/VIX drifted after 2022, each fixed line was also tested as a rolling percentile of the
past 252 days, with a cut-off that fires about as often (SDEX/VIX ≤ 3rd pct, TDEX/SDEX ≥ 90th, VXN/VIX ≥ 92nd).

| Signal | Fixed line, NQ 20d excess | Rolling percentile, NQ 20d excess |
|---|---|---|
| SDEX/VIX capitulation | **+4.7%** (1.2, 8.1), 5d **+2.8%** | −0.6% (−2.7, +1.5), 5d +0.2% |
| TDEX/SDEX uncrowds | **+2.1%** (0.6, 3.6), dev +2.6 / oot +0.6 | **+1.2%** (0.1, 2.3), dev +1.3 / oot +1.1 |
| VXN/VIX tech stress | **−2.2%** (−4.1, −0.5), dev −1.7 / oot −3.1 | −1.2% (−2.4, −0.1), dev −1.5 / oot +0.1 |

**The fixed lines work better.** The capitulation edge disappears as a percentile: "SDEX/VIX < 2" only happens
when VIX is very high, which is the point, whereas "lowest 3% of the past year" also fires in calm years.
Only "tail hedges uncrowd" is steadier as a percentile (same size in both samples), but its effect is smaller.

## Caveats

- **Small samples.** The best signal (`skew_capitulation`) has 14 episodes, 3 since 2023. NQ and ES are 93%
  correlated, so agreement between them is not independent confirmation.
- **Many tests.** 15 signals × 2 symbols × 4 horizons: a few "significant" results are expected by chance. Weight
  the ones that agree across dev and oot, horizons and both symbols (above in bold).
- **Overlap.** 20-day windows from nearby episodes overlap; the bootstrap treats episodes as independent, so the
  intervals are somewhat too narrow.
- **Fixed thresholds drift.** SDEX/VIX never rose above 4.5 after 2022 (it often did before), and VXN/VIX has sat
  mostly above 1.26 since 2023, so VXN/VIX ≥ 1.37 fires more often now. Rolling percentiles were tested and did
  *not* do better (see above), but keep an eye on how often each line fires.
- **Intraday points** (`rth_range_pts_median`) mix eras with very different price levels; use the % and σ columns.
- **Futures close at 17:00 vs settlement.** TradingView's daily futures close is the settlement (≈16:00 ES/NQ);
  this study anchors on the 17:00 session close. The difference is small but not zero.

## Is VIX "stretched"? Spring and decomposition measures vs the z-score (`vol_signals/spring.py`)

Features use rolling windows only; dev = to 2022, oot = 2023 on; cut-offs fitted on dev. Results in
`vol_signals/results/spring_*.csv`.

| Measure | Rank correlation with VIX change over 20d (dev / oot) |
|---|---|
| Spring: log(VIX/VIX3M) | -0.47 / -0.42 |
| OU displacement (rolling 252d fit) | -0.36 / -0.33 |
| Robust z: log VIX vs 252d median / MAD | -0.36 / -0.32 |
| Baseline: 30d z-score | -0.29 / -0.25 |
| Energy (potential + kinetic) | 0.01 / -0.18 |

- Top-5% days: spring -26% VIX over 20d (83% of the time), robust z -21% (84%), z30 -15% (80%). NQ 20d excess return
  after top-5% days: robust z +3.4% (oot +6.2%), spring +3.2% (oot +3.6%), z30 +1.1% (oot +0.8%, CI spans 0). Days
  overlap, so these CIs are too narrow.
- Recoil (OU-stretched and the 3-day velocity turns down, n=38 NQ): ranges over the next 20 days 6-18% smaller than
  the prior 20; NQ 5d +0.9% excess, 71% up (CI just spans 0). Still-stretching days: ranges +28-32%, NQ 20d -1.1%.
- Spring spike with the equilibrium (VIX3M) not moved (n=20, 1 oot): VIX -23% over 20d, NQ 20d +2.0% excess
  (CI +0.5 to +3.3%), 85% up. Spike with the equilibrium moved (n=51): VIX still -21%, but futures excess ~0 and
  ranges +20%.
- No value: fitted half-life does not predict decay speed (rank corr ~0 dev, negative oot); energy adds nothing over
  displacement; the coil (VIX and vol-of-VIX both in their bottom 20%) gave 9 events and no effect.

## Stage 1: more stretch measures (`vol_signals/stretch_stage1.py`)

Common sample from June 2011 (all measures available); dev = to 2022, oot = 2023 on; top-5% cut-offs fitted on dev.
Results in `vol_signals/results/stretch_stage1.csv`. Rank correlation with the change in log VIX over the next 20 days
(more negative = better at flagging a stretch that unwinds; `har_pred20` is a forecast of the change, so positive):

| Measure | dev | oot | NQ 20d excess after top-5% days (dev / oot) |
|---|---|---|---|
| Two-sided HP cycle, 63d (LOOK-AHEAD, reference only) | -0.64 | -0.57 | +3.9% / +4.3% |
| Spring: log(VIX/VIX3M) | -0.47 | -0.42 | +3.2% / +4.3% |
| Mahalanobis distance of curve shape (signed) | -0.43 | -0.39 | +2.3% / +2.4% |
| HMM probability of the spike state (walk-forward) | -0.39 | -0.45 | +4.8% / +10.6% (12 days, one episode) |
| Hamilton filter | -0.43 | -0.31 | +2.1% / +5.6% |
| Percentile rank (1y) | -0.42 | -0.33 | +2.8% / +3.1% |
| HAR 20d forecast (sign flipped in reading) | +0.41 | +0.35 | ~0 |
| 30d z-score (baseline) | -0.32 | -0.25 | +1.3% / +0.8% (CI spans 0) |
| Conditional percentile given VIX3M | -0.30 | -0.30 | +1.9% / +0.1% |
| One-sided HP 126 / 63 / 21d | -0.21 / -0.14 / -0.05 | -0.16 / -0.14 / -0.09 | ~0-1% |
| HAR residual, HMM displacement | ~-0.12 | ~-0.10 | ~0-3% |
| Curve PCA slope / curvature, VRP | ~0 | ~0 | ~0 |

Top-5% days overlap, so the CIs in the CSV are too narrow. HMM spike probability is also the best predictor of the
next 5 days' range (rank corr 0.75 dev / 0.60 oot vs 0.61 / 0.61 for the spring).

## Stage 2: combining the measures (`vol_signals/stretch_stage2.py`)

Walk-forward 2015-2026 (train on all earlier days, 20-day gap before each test year), 17 features. Rank correlation of
out-of-sample predictions with the outcome (2015-2022 / 2023-2026; 90% block-bootstrap CIs in `stretch_stage2.csv`):

| Target | Spring alone | z30 alone | Ridge, all features | LightGBM, all features |
|---|---|---|---|---|
| VIX change 20d | **0.47 / 0.42** | 0.31 / 0.24 | 0.36 / **0.44** | 0.37 / 0.34 |
| NQ return 20d | **0.11 / 0.16** | -0.09 / -0.07 | 0.09 / 0.13 | 0.08 / 0.15 |
| ES return 20d | **0.17 / 0.18** | -0.02 / 0.01 | 0.11 / 0.10 | 0.08 / 0.11 |
| NQ avg range next 5d | 0.66 / 0.52 | 0.37 / 0.43 | **0.75** / 0.66 | 0.74 / **0.67** |
| ES avg range next 5d | 0.67 / 0.60 | 0.33 / 0.46 | **0.72** / 0.64 | 0.72 / **0.66** |

- Stretch and direction: combining does not beat log(VIX/VIX3M) alone; the trees add noise.
- Range: combining helps (+0.05 to +0.15), and a linear model does as well as the trees. SHAP (model to 2022): range is
  driven by the VIX level (35%), VXN/VIX (14% for NQ), HMM spike probability (9%), percentile rank and VIX9D/VIX.
  For the VIX change the spring dominates (22%), then VXN/VIX (10%); the z-score contributes 2%.

## Volatility Adjusted Pivots (`vol_signals/pivots_study.py`)

Same rules as the TradingView indicator (futures day, touch = high/low reached the level, hold = touched and closed
back on the open's side). Six types x adjustment strengths 0-1, NQ and ES, 2010-2026. Baseline: placebo levels at
every distance from the open (in implied moves); a pivot's expected hold = the placebo hold rate at its distance.
Results: `vol_signals/results/pivots_*.csv`.

- No pivot type holds better than an arbitrary level at the same distance. Touch-weighted excess hold is within
  +/-1 point for every type and strength, dev and oot (e.g. Floor raw: NQ hold 48.2% vs 47.8% expected, ES 48.9% vs
  48.7%). Hold rates are driven by distance and drift (supports hold ~54%, resistances ~43% because of the upward drift).
- The volatility adjustment does not improve holds, and it makes touch rates LESS consistent between calm and stressed
  days (mean gap rises from ~0.02 at strength 0 to ~0.07 at strength 1 for Floor): yesterday's range already carries
  the current volatility. Raw Floor / Camarilla / Woodie are the most regime-consistent; implied-move levels the least.
- One real level: the prior close (implied-move PP) on NQ holds 50.1% vs 46.4% expected (z = 4.6; dev 3.6, oot 3.0).
- Floor touch rates (NQ, all days): PP 74%, R1 47% / S1 41%, R2 17% / S2 18%, R3 5% / S3 8%, R4 1% / S4 3%.

## StatMap (volatility regime) - historical statistics (`vol_signals/statmap_study.py`)

Levels rebuilt walk-forward exactly as the TradingView indicator (implied-move units, last 250 candles in the same
VIX/VIX3M regime) on 1-minute NQ / ES 2010-2026, for RTH sessions, futures days and 4H candles. Results:
`vol_signals/results/statmap_summary.csv` (+ per-candle paths in `statmap_paths.parquet`).

- Calibration: the adjusted levels hit their labels in every regime (NQ RTH median manipulation reached 49.5% calm,
  50.4% normal, 53.8% stressed). The original unadjusted median (last 60 candles in points) is reached 46% in calm
  regimes and 69-79% in stressed ones: too tight exactly when it matters. Stable dev vs oot.
- The first side to touch its median manipulation level is the candle's final direction 62-67% of the time.
- After the first "dist 75% reach" touch, price reached the same side's dist median before returning to the open 58%
  (NQ RTH / day; 65% on stressed days), 50% on 4H.
- Both medians of manipulation touched (two-sided candle): 46-52%, highest when stressed. Close beyond the median
  manipulation line 69-78%; beyond the median distribution line 28-34%.
- Mechanical level-to-level trades break even: fading the first manip-median touch (stop at manip 25% reach, target
  the open, else exit at the close) and continuing from dist 75% reach (target dist median, stop the open) both have
  expectancy within +/-0.07R in every candle type and regime.

### How price moves through the StatMap levels (`vol_signals/statmap_paths.py`)

First arrival at each level, then which neighbouring level is hit next, against the chance rate for those distances
(a driftless path from a level between neighbours a and b reaches b first with probability (level - a) / (b - a)).
Results: `statmap_transitions.csv`, `statmap_hilo.csv`, `statmap_extension.csv`, `statmap_timing.csv`.

- Next-level odds match chance within about +/-3 points at every level: the levels are good distance markers but not
  barriers or magnets. Exception: the dist median, where price turns back 3-6 points more often than chance (up to
  14 points in stressed RTH sessions).
- Once a level is touched, the candle closes beyond it about 50% of the time at every level.
- After first touching a level, the candle returns to the open: m75 86%, m50 68%, m25 45%, d75 32-36%, d50 16-18%,
  d25 6% (NQ RTH / day). It finishes in that level's direction: 57%, 66%, 77%, 81-84%, 90-92%, 97%.
- High / low order: bullish candles made their low first 89% of the time, bearish candles their high first 85-89%.
- NQ RTH high / low timing: 28% / 33% of highs / lows in the first half hour, 26% / 18% in the last hour; stressed
  sessions put more extremes in the last hour (31% of highs, 27% of lows).

### StatMap from known information only (`vol_signals/statmap_conditional.py`)

Systematic view: only what is known at the decision time. dev = to 2022, oot = 2023 on; a condition counts only if
both agree. Results: `statmap_seq.csv` (before the open), `statmap_live.csv` (at 25 / 50 / 75% of the candle).

- Before the open, the prior candle / session predicts SIZE, not direction. After a two-sided-wide or a big down
  prior candle, both dist medians are 7-12 points more likely and two-sided candles 8-13 points more likely (4H,
  London <- Asia, RTH <- London / prior RTH). After a range or a candle that never touched a manip median, both
  dist medians are about 12 points less likely. Direction effects are 3-6 points at most: a day closing beyond +dist
  median -> next day's first manip touch up 59% / 57% vs 54% / 52%; a 4H opening above the prior high -> first manip
  up 63% / 63% (n = 231).
- While the candle runs, the deepest level reached so far says a lot about where the candle closes against its OPEN
  (e.g. 4H halfway with +d75 reached and the downside untouched: 79% / 79% bullish), but almost nothing about the
  move from the CURRENT price: the share of candles closing above the checkpoint price is 52-56% overall (drift) and
  at most 58-62% in the best states (n 100-300), with average remaining moves of 0.01-0.17 dist medians.

### Unhit levels from the prior candle / session (`vol_signals/statmap_unhit.py`)

The prior candle's StatMap levels it never reached (and not reached before the next one opened) vs a price at the
same distance from the next open (chance, from the next candle's own excursion distribution). Results:
`statmap_unhit.csv`. Unhit levels are not magnets: in the next candle they are hit at chance or below (4H: 24% vs 28%
expected, dev and oot alike; D 25% vs 26%; London <- Asia 29% vs 30%; RTH <- London 49% vs 48%; RTH <- prior RTH 18%
vs 20%), and within three candles exactly at chance (4H 49% vs 49%). Levels in the prior candle's direction are hit
more often (39-61%) only because they sit closer to the new open.

### When the high / low is made, and whether the current extreme holds (`vol_signals/statmap_timing.py`)

Results: `timing_day_parts.csv`, `timing_rth_buckets.csv`, `timing_holds.csv` (dev / oot agree closely throughout).
- Futures day: the high came from RTH 10:30-16:00 37% / 39%, Asia 17% / 20%, the 16-17 close 15% / 10%, RTH first
  hour 13%, London 13% / 11%, pre-NY 5% / 7%; the low from RTH 10:30-16 36% / 34%, Asia 25%, RTH first hour 15% / 14%,
  London 12% / 13%. Stressed days: more lows in Asia (32%) and more highs late in RTH (42%).
- RTH: 22% of highs and 25-26% of lows in the first 15 minutes; 14-16% of highs and 10% of lows in the last 15
  (stressed: 22% / 16%); 11:45-13:45 is quiet (1-2% per 15 minutes).
- Whether the extreme so far holds depends mainly on how far price is from it (in dist medians) and how long ago it
  was set. RTH at 12:45 (50% elapsed): the low holds 66%; set early in the session 79-80%, set recently 32-35%; price
  more than 0.5 dist median away 80-85%, more than 1 away 94-98%, within 0.1 of it 9-11%. Lows hold more often than
  highs throughout (drift). If broken, the median extension is about 0.25-0.5 dist median.

### Session / candle structure - nqstats-style (`vol_signals/timing_structure.py`)

Results: `timing_structure.csv`. Replicates the nqstats.com Noon Curve and IB Breaks on 2010-2026 data with a
2023+ out-of-sample check, and extends both to 4H / D / W / M candles and the Asia / London / RTH / NY sessions.
- Noon TBR 08:00-16:00: high and low in opposite halves 73% / 72% (nqstats 72.8%), both AM 22% / 24% (21.8%),
  both PM 5%. Q2 broke the Q1 high only -> among opposite-half sessions, AM low / PM high 79% / 83% (82.1%); low only
  -> AM high / PM low 72% / 78% (72.4%). Those are conditioned on "opposite halves", known only at the close; the
  known-at-noon version: after Q2 breaks only the Q1 high, the PM makes a new session high 66% / 66% and a new low
  22% / 17%; after Q2 breaks only the Q1 low, a new low 53% / 57% and a new high 23% / 19%.
- RTH IB (09:30-10:30, nqstats rules): high broken by noon 47% / 47% (47.0%), low 40% / 40% (39.8%); by the close
  64% / 62% and 55% / 55%; either side 96%. IB closed above mid + low first: IB high broken by noon 72% / 76%, by the
  close 83% / 85% (nqstats 74% / 84%).
- The same patterns hold on every candle and session with Q1 as the "IB": e.g. 4H above mid + low first breaks the
  Q1 high by the halfway point 68% / 74% (low 21% / 20%); the Q2 signal on 4H: new high in H2 69% / 71% after Q2
  broke only the Q1 high. RTH sets its high or low in Q1 87% of the time; bullish candles make the low first 87-95%.

### Directional bias from known information (`vol_signals/bias_study.py`)

Results: `bias_study.csv` (dev / oot for every group).
- Before the open, almost nothing shifts direction by more than 3-5 points consistently: HTF position (4H / RTH in
  the day's levels, D in the week, W in the month), the HTF state so far, RTH open vs the prior RTH range and the
  overnight range, gap size, overnight direction, 4H block, tech stress, VIX/VIX3M flip back below 1 and regime all
  leave bullish / first-manip-up within a few points of the base rate (e.g. RTH bullish 54% / 54%; after a gap down of
  1-2 manip medians 58% / 58%; RTH opening between the day's +manip median and +dist75 50% / 49%).
- The Q2 signal (known at the halfway point) is the bias tool, and context mostly does not change it. Measured as the
  same-side minus opposite-side extension in the second half: 4H +40 / +41 points (up) and +31 / +34 (down); RTH
  +52-60 / +39-45; daily +21-36. Strongest: RTH when the day is one-sided up so far (+62 / +63), RTH opening above the
  prior RTH high (+60 / +59), the 10:00 4H block (+51 / +52). Weakest: the 06:00 4H block (+24-27), whose second half
  contains the 09:30 open and often extends both ways.
