# Where we are: research and indicator status

*15 December 2026. Covers three GitHub repos, the Claude Code sessions that built them, and the scripts saved in
TradingView.*

## 0. The short version

- **Repos.** Research lives in `nq-futures-stats-research`. Indicators live in `Pinescript-indicators-`, with
  Tradovate ports in `tradovate-indicators`. All three repos are **public**.
- **Consolidated.** Four research branches and one Pine branch had never been merged. On 15 Dec all of them were
  merged into `main` in both repos, and both repos were reorganised (section 6).
- **Size.** About 30 studies on 1-minute NQ / ES / GC data back to 2010. There are 91 distinct Pine
  indicators on GitHub, and more in TradingView that never reached GitHub.
- **Six things the studies keep finding:**
  1. **Size is predictable; direction mostly isn't.** Range and volatility carry over: VIX family vs next-day range
     0.6–0.8, session size forecasts, range size vs normal. Direction from levels, shapes, sessions, HTF
     alignment, delta or models is at or near a random walk.
  2. **Levels are maps, not magnets.** Pivots, StatMap levels, naked POCs, VWAP, session levels and prior-day
     levels get hit as often as an arbitrary level at the same distance. Their touch odds are real and stable, so
     they are useful as distance and probability markers. They don't attract or repel price.
  3. **Geometry explains most "conditional" stats.** Close position → first break, IB close third → break side,
     rejection → back to mid and the Noon Curve all mostly reflect where price already is. A random walk or
     donor-path baseline reproduces most of each.
  4. **NQ / ES upward drift is real.** It shows up as asymmetry: sell-offs get bought, highs come late, and
     supports hold more than resistances. Gold doesn't share it.
  5. **The real conditional effects are small, 3–10 points.** Range size vs normal and the day's range used both
     hold out of sample. Also: IB acceptance on NQ / ES (+4–5 pts vs baseline), NY AM → NY PM continuation after a
     trend up (+10), and NY AM delta agreeing with direction (NY PM takes the NY AM high 72% / 69% vs 45% / 47%).
  6. **Mechanical entries fail after costs.** The last two survivors, from the pre-registered scalping blueprint
     (ORB continuation + EMA9 reclaim, narrow-IB fade + EMA9/21 cross), failed out of sample on 16 Dec: losses on
     OOT (Jul 2025 → Nov 2026) and the 2012–19 lockbox, with no edge over a random direction.

---

## 1. Repos and branches

| Repo | Visibility | Branches |
|---|---|---|
| `TamaraKGreen/nq-futures-stats-research` | public, ~385 MB (includes data) | `main`: 4 research branches merged 15 Dec |
| `TamaraKGreen/Pinescript-indicators-` | public | `main`: 1 branch merged 15 Dec |
| `TamaraKGreen/tradovate-indicators` | public | `main`; 3 indicators converted (see 4.3) |

Branches merged in the research repo:

| Branch | Session that made it | Contents |
|---|---|---|
| `ccr-5d2040e9-8qh9a7` | "Trading session rotation hypothesis" (3–4 Dec) | session rotation / profiles phases 1–4, session size forecast, statistics catalogue, Session Odds Pine generator, session delta test (TradingView footprint), naked session POC study |
| `claude/peaceful-meitner-dvg3zh` | "Pivot analysis inventory" (9–10 Dec) | floor / Camarilla pivots daily and weekly, checks of the old pivot notebook and indicator, PDH / PDL sweeps; NinjaTrader data top-up to 9 Dec 2026 |
| `claude/nq-scalping-strategy-ms77sk` | "NY RTH trading plan with auction market theory" (28 Nov) | `research/blueprint/`: pre-registered RTH scalping system, phases 0–2b |
| `claude/magical-gates-y45lry` | "Range statistics analysis" (11–15 Dec, this one) | range descriptive stats, range breaks in context (+ explorer page), HTF alignment, 4h pullback zones, VWAP retest, IB rejection |

Other Claude sessions with no repo output: "Linda Raschke trading strategies" (a chat summary) and "Video content
analysis" (one video judged to be an ad). "VIX, SDEX, VOLI, TDEX indicators" built the volatility indicators
(Pine repo folder `Volatility and options`).

---

## 2. Data

| Dataset | Span | Where |
|---|---|---|
| NQ research set with order flow (buy / sell volume, delta, trades) | 2020-01 → 2026-11, dev / OOT split | `research/data/` (private repo `nq-research-data`; `load.py`) |
| 15-year 1-minute NQ / ES / GC | NQ 2010-06, ES 2011-12, GC 2013-07 → Nov 2026; NinjaTrader top-up to 9 Dec 2026 on the merged branch | `research/data/raw_15y/` (`build_15y.py`) |
| Daily VIX family, VOLI, SDEX / TDEX, breadth, VIX futures curve | 2004 → Nov 2026 | `research/volatility/data/` |
| TradingView 1h footprint (session delta) | 2023 → Nov 2026 | only through `research/delta/session_delta_test.pine` |

Everything is in New York time. See `DATA.md`.

---

## 3. Research inventory

Verdicts: **holds** = survives the study's own out-of-sample / holdout check. **Geometry** = true, but a random-walk
or matched baseline gives the same. **Failed** = didn't hold or lost after costs. **Descriptive** = frequencies only,
no claim of an edge.

### 3.1 Price structure: ranges, sessions, levels

| Study | Where | Verdict and headline |
|---|---|---|
| Range size descriptive (daily, sessions, 4h / 1h / 30m / 15m; NQ / ES / GC) | `research/ranges/descriptive.py` → `research/output/range_descriptive/` | **Descriptive.** Distributions, time of day, weekday, VIX regime, persistence, session links. |
| Range breaks in context: breaks, MFE / MAE, retracement, timing, about 60 contexts, geometry baseline | `research/ranges/break_context/` → `research/output/break_context/README.md`; explorer page | **Mostly geometry.** Holds: range size vs normal, the day's range used, speed into the break (for extension). Location, level, VWAP, MA and HTF contexts mostly change direction, not outcomes. 15 Dec: clock horizons (11:00, RTH close), per-slot views and "takes the high / low": which side gets taken is geometry too (section 14). 16 Dec: retest-then-go, MFE timing, visits, candle anatomy, previous-range sweep, news days, ORB → IB: mostly geometry; a release inside a 15m / 1h range makes breaks two-sided, and equity daily ranges that closed below / swept the prior low extend more (section 15). |
| HTF alignment (prior 4h / 1h direction → 1h / 30m / 15m breaks) | same, section 12 | **No directional edge.** Follow-through +1–3 pts with the HTF; gold's against-HTF breaks retrace less. |
| IB rejection (first IBH / IBL test, 5-min close back inside vs beyond) | same, section 13; `ib.py` | **Mostly geometry.** A rejection returns to the IB mid 11–17 pts more often than an acceptance, but the baseline shows the same gap. NQ / ES first tests are accepted 4–5 pts more than baseline. Gold rejections add about 4 pts. |
| 4h candle pullback zones (20% bands) | `research/ranges/pullback_4h.py` → `research/output/pullback_4h/` | **Mostly geometry.** NQ / ES pull back into deep zones 3–4 pts less than the baseline; bear candles bounce more. |
| Older 15 / 30 / 60-min range work (retracement, side broken first, continuation) | `research/ranges/*.py`, `research/output/continuation*`, `direction_dev*`, `summary_dev.txt` | Direction **failed** (near random walk); retracement descriptive. |
| Session profiles (Asia / London / NY AM / NY PM): rotation, shapes, sequences, phases 1–4 | `research/stats/session_*.py` → `research/output/session_profiles_SUMMARY.md` | **Holds:** size carries over (forecast beats "usual size" in holdout and OOT, NQ and ES); up moves hold and down moves get bought; 47 one-step links, mostly size. **Failed:** rotation after two trends, next-session shape or direction, levels attracting price, Noon Curve and IB breaks by session (geometry). |
| Session size forecast and calculator | `session_size_forecast*.txt`, `session_relative_size*`, `session_patterns.html` | **Holds** (median miss 25–28% vs 29–32% for "usual size"). VIX / VXN add little. |
| Floor / Camarilla pivots, daily and weekly | `research/pivots/` (README, 15 sections) | **Descriptive** touch / close / timing tables by condition. **Geometry** for reactions: pivots behave like placebo levels at the same distance. The old notebook / Daily Floor Pivots tables leave out Mondays and roll days. |
| Prior-day high / low sweeps | `research/pivots/pdhl_sweeps.py`, README 1.15 | **Descriptive:** how often taken, swept back, overnight vs RTH, number of visits. |
| VWAP retest after 10:00 (edgeful claim) | `research/vwap/` → `research/output/vwap_retest/` | **Replicated** (95.4% NQ, last 12 months); **geometry**: a donor baseline gives 94–96%. No magnet. |
| Naked session POCs | `research/naked_poc/` | **Geometry.** Fill rates equal the random walk at the same distance; no bounce edge. Useful as a distance map. |
| Hourly stats, 8 AM range, value area / POC / gap opens, first-90-min bias, key levels, StatMap | `research/stats/`, `research/output/*.txt` (main branch) | Mixed. See `research/prior_work/NQ_research_inventory.md` sections 2 and 5: the location → level-reach odds hold; direction and level-touch trades failed. |
| Value-area re-entry ("open outside, close back inside, traverse"; 16 Dec) | `research/value_area/` (explorer page) | **Geometry.** Far edge reached ~47%, not 90%, and a random walk from the trigger gets the same, on every range 1h to weekly, NQ / ES / GC. 90% only when the close is already near the far edge. One steady extra: ES / NQ RTH opens above the prior value area fill down +4–6 pp over the walk. |
| Session direction (IB / NY AM / RTH close vs open) by golden pocket, London vs Asia, open vs Asia / London (1 Jan 2027) | `research/stats/session_direction.py` -> `research/output/session_direction/README.md` | **Mostly a coin flip with drift.** One survivor: opens below both the Asia and London lows give a bullish IB 61% vs 50% (n 450); ES weaker. Golden pockets and the London / Asia pattern add nothing. |
| RTH hits of the Key Levels indicator's levels and what follows (1 Jan 2027) | `research/stats/level_hits.py` -> `research/output/level_hits/README.md` | **Mostly distance.** Leads: PDH retested from above breaks 60% vs 49%; Asia high from below breaks 46% vs 52%; ES leans the same way. 5-minute accept / reject works the same at arbitrary levels. |
| Prior range: open vs the prior range (IB, sessions, day, 4h, 1h, 30m, RTH vs overnight, London vs Asia; 16 Dec) | `research/ib_prior/` (explorer page) | Descriptive. Opening in the upper half of the prior range takes the prior high first ~64-75%, lower half the prior low first, on every range type. 4h 02:00-10:00 bars almost always take a prior extreme, quiet bars often neither. RTH IB: the extreme formed last breaks first 61-70%. |
| Hourly level retracements (each hour's high / 75% / mid / 25% / low / open / close; next hour, 11:00, RTH close, 17:00, RTH only; 17 Dec) | `research/hourly_levels/` (explorer page) | Descriptive. Overnight hour mids come back by the RTH close 91-97%, but only 64-87% counting from the RTH open. Next hour: mid 68% median, fast (4-6 min) and shallow (~0.1 hour width against). Narrow hours 78-81% vs wide 57-59%; up hours retake the high ~70%. Reproduces the earlier notebook (07:00 mid 94.1%). |
| FVG / iFVG as directional bias | `research/fvg/`, `research/output/fvg_direction.txt` | The FVG → RTH direction figure was **overlap-biased** in the notebook. |

### 3.2 Volatility (VIX family)

`research/volatility/README.md`.

| Part | Verdict |
|---|---|
| Fear-gauge signals → NQ / ES direction (1–20 days) | Weak. High fear → higher, noisier forward returns. Small samples. |
| Move size: implied vs next-day range; Expected Volatility zones | **Holds.** Corr 0.6–0.8; stress states run 20–45% wider than VIX implies. Use VXN, not VOLI, for NQ zones. |
| Intraday by condition; IB deep-dive | **Holds:** stressed days are bigger and messier, extremes come later, washout → gaps fill. IB size drives two-sided days and extension. The first IB break is a coin flip for the close. |
| VIX futures curve / VIX/VIX3M flip-back | The VIX/VIX3M flip-back is the useful one; VX1 / VX2 carries no edge. |
| Stretch measures, stages 1–2 (spring, HMM, HAR, ML) | Combining helps range, not direction; log(VIX/VIX3M) alone is as good for direction. |
| Volatility Adjusted Pivots | **Failed.** No better than placebo; the indicator was removed. |
| StatMap (vol regime): calibration, paths, known-info, unhit, timing, structure, bias | Levels are **well calibrated** but **not barriers** (next-level odds = chance ± 3). Before the open, the prior candle predicts size, not direction. Level-to-level trades break even. |

### 3.3 Strategy and entry tests

| Study | Where | Verdict |
|---|---|---|
| OOS scorecard (fades / breaks at ONH / ONL, PDH / PDL, hour levels, ORB, fib / ADR, IB breakout / second side, scalps) | `oos/`, `research/prior_work/scorecard.md` | **Failed** after costs in both periods. One order-flow rule: don't fade into strong aggressive delta. |
| ATR breakout and variants; Kuant Gapline ORB; StatMap reversion | `research/strategies/`, `research/output/atr_*`, `gap_orb_*`, `statmap_reversion.txt` | See the files. Momentum held longer pays (the ATR breakout pattern recurs in the blueprint). |
| **Scalping blueprint** (pre-registered) | `research/blueprint/` | Phase 1: no directional bias layer; hour-extreme take probabilities are usable. Phase 2: no entry family passes alone; 1m iFVG inside a 5m FVG + "toward nearer level" is borderline. Phase 2b: **two cells pass** (ORB continuation → EMA9 reclaim → 1.5R, +3.8 pts/trade, 6/6 years; narrow-IB fade → EMA9/21 cross → IB mid, +4.7). Above the multiple-testing level, but not by much. **16 Dec, phases 3–5: both fail OOT and the lockbox** (no edge over a random direction outside Dev); the meta-label filter made it worse; phase 6 not built. |
| "AI Trading Playbook" 5-min ORB and VWAP trend, NQ / ES / GC (2 Jan 2027) | `research/strategies/playbook_orb_vwap.py` → `research/output/playbook_orb_vwap/` | VWAP trend **replicates gross** on NQ (Sharpe 2.33 in the study years) but **fails after costs** on all three. ORB: weak on NQ (0.45 net, t 1.8), nothing on ES, gold lost to costs. |

### 3.4 Order flow

| Study | Where | Verdict |
|---|---|---|
| Session delta (TradingView footprint, 2023–26) | `research/delta/` | Delta repeats direction about 80% of the time. One survivor: NY AM up + delta agrees → NY PM takes the NY AM high 72% / 69% vs 45% / 47%. TradingView delta correlates only 0.6 with the repo feed. |
| Order flow as a feature (blueprint, oos) | `research/blueprint/results`, `oos/orderflow.py` | No gain as a bias feature; the "don't fade strong delta" rule held. |

### 3.5 Earlier work

`research/prior_work/`: 31 notebooks (StatMap, hourly retracements, candle continuations, range analysis MTF,
fractal model, FVG, IB / ORB, magic hours, rangelab ...), `NQ_research_inventory.md` (21 Nov), `NQ_best_stats.md`
and `NQ_stat_shortlist.md`. Many indicators' hard-coded tables come from these notebooks (see 4.4).

---

## 4. Indicators

### 4.1 Pinescript-indicators- (GitHub)

**95 indicators**, one folder per group below (the 5 duplicate copies were deleted on 15 Dec). The full list, with
titles and Pine versions, is in that repo's `README.md`. In outline:

| Group | Count | Examples |
|---|---|---|
| Volatility and options (backed by the vol study) | 12 | Volatility Dashboard (Fear Gauge), Expected Volatility (VIX/VIX3M), IB / Opening Range / Session / OHLC StatMap volatility regime, Tech Stress, Term Structure Flip, GEX Dashboard, 0DTE GEX Levels, Options Probability Levels, Options Skew Smile |
| Initial balance and opening range | 10 | IB ORB Live Stats, IB/ORB Statistical Mapper, IB Statistical Mapping, IB & Extensions DOW / Z-Scores, NQ Stats IB, NY ORB + LTF, Weekly IB, Session First / Opening Bar Range |
| Sessions | 13 | Session Odds (generated from the session research), Session Volume Profile (naked POC research), Session Statistical Levels, Session Range Projections, Session Raid Stats, Session Range Candles, Session highs / lows / opens, Session std devs, 6–9 session, NY vs Asia, ALN profiler, Pre-market session stat map, Sessions & VP |
| StatMap and statistical projections | 10 | NQ Statistical Mapper, OHLC StatMap (MTF), Statistical OHLC Projections, Session Based Statmap, Range Projections, Daily Statistical Range, Statistical Daily Profile, ADR Levels, Range Probability, Price Distributions |
| Time-based ranges, retracements and hourly | 18 | Forming Range Odds (generated from the forming-range study), DTT Time Based Ranges, Time based ranges / retracement (+ DOW), NQ Hourly Retracement Levels, Hour Stats with Levels, Hourly Time Levels, AM TBR, Magic Hours, Historical High/Lows 30-min, HTF Candle Stats by time of day, 4H HOD/LOD Checkpoint, 4H Candle Curves, Noon Curve, RTH Breaks, NQ Stats all-in-one |
| Levels, pivots and VWAP | 10 | Session & HTF Key Levels (levels, historic and live stats tables, 1 Jan 2027), Key Levels (daily profile + options, 17 Dec), Daily Floor Pivots, Statistical VWAP (Session / RTH), MTF OHLC Lines + retracement stats, Daily close stats, Daily High/Low probability zones, Expected Volatility (original), VP History Widget |
| ICT and market structure | 8 | Sweep · CISD · FVG · Key Levels, HTF Sweep Model with CISD, HTF Sweeps & Liquidity, CISD with fib extensions, First presented FVG, MTF Swing Highs / Lows (+ key levels), Pivot Order Blocks |
| Systems, oscillators and regime | 14 | Momentum & Squeeze (with publishing guide, 1 Jan 2027), 8020 System, ATR Breakout, Reversal Breakout System, Inside / Outside bar stats, Deviation based reversion, Confluence Suite, Oscillator Suite, TTM Squeeze Divergence, Adaptive Vol-Adjusted Momentum, HMM Regime Probability, Leptokurtic Directional Bias, MTF Bollinger Trend Stop, MTF market analysis toolkit |

### 4.2 Research-repo Pine and generators

- `research/scripts/build_pine_session_odds.py` writes `Session Odds - NQ Stats.txt` from the session research.
  Re-run it after the session studies change.
- `research/pivots/indicator_tables.py` writes the statistics tables in `Daily Floor Pivots.txt`.
- `research/stats/key_levels_tables.py` prints the historic arrays in `Session and HTF Key Levels.txt` from the session
  direction and level hits studies; paste them over the `h_...` arrays there.
- `research/ranges/break_context/build_pine_forming.py` writes `Forming Range Odds.txt` from the forming-range
  CSVs (section 16 of the range breaks study).
- `research/delta/session_delta_test.pine` is a research tool (footprint counts), not a chart indicator.

### 4.3 tradovate-indicators

Pine → Tradovate JavaScript ports: `Statmap_Session.js`, `Statmap_HTF.js` (with session memory for history) and
`FVG_IFVG_KeyLevels.js`, plus a `dev/` harness. That session stopped before a planned batch of **33 picked
indicators** (first batch: ATR Breakout, MTF Bollinger Trend Stop, IB ORB Live Stats).

### 4.4 Indicators whose numbers the research has since corrected or questioned

| Indicator | Issue found | Source |
|---|---|---|
| Daily Floor Pivots | Tables come from a notebook that left out Mondays and roll days; fixed NQ 2013–25 numbers are shown on every symbol; "continue / reject" figures measure the rest of the day's range, not reactions | `research/pivots/README.md` section 2. **Fixed 16 Dec**: tables regenerated per symbol by `research/pivots/indicator_tables.py` |
| Expected Volatility (original, root folder) | VOLI zones mean different odds on NQ than ES; use VXN for NQ | vol study part 2. **Fixed 16 Dec**: Auto setting uses VXN on NQ |
| IB / ORB stats indicators showing close-third → first-break or rejection odds | Mostly geometry (a random walk gives about the same) | prior inventory section 5; break_context sections 1 and 13. **Noted 16 Dec** under the NQ Stats IB and IB Statistical Mapping tables |
| NQ Stats Noon Curve | The nqstats figure is conditioned on the outcome; by session it matches a random walk | inventory section 6; session summary section 4. **Noted 16 Dec** under the table |
| StatMap-family "magnet" or "reaction" readings | Levels are calibrated distance markers, not barriers | vol study StatMap sections |
| Session Volume Profile POC labels | Revisits are distance, not attraction | `research/naked_poc/README.md` |

### 4.5 TradingView-only scripts

Your TradingView account holds well over 200 scripts. Many are third-party copies (LuxAlgo, TTrades, Artas,
quantifytools ...) or shared copies (JF, Fermalosi). Your own scripts that don't appear on GitHub under any matching
title include the following. These were matched by name from a search capped at 50 results per query, so
**confirm before relying on this list:**

- Session Statistical Range Mapping (v111)
- Sessions, OR and key levels (v70)
- Sessions – key levels and gaps (v56)
- Sessions – stats (v56)
- Sessions, range deviations & stats (v45)
- Session Levels & Stats – London & NY
- Session Delta Profile
- Session Extension Gauge
- Session-Anchored Probability Cone
- DR/IDR Stats and expansion models
- ORB / IB / FVG Statistical Map (published)
- Weekly IB Statmap / Weekly IB Statistical Levels
- Magic Hours Simulator · Stats Table
- NQ 10:00 Open — Retracement Levels + Reach Stats
- NQ Open Probability Overlay
- MTF OHLC – hour of day retracement stats
- Candle Partition Statistics with IQV and Chi2
- Python-Matched VWAP Suite
- Session & RTH VWAP + PyVWAP (v30, newer than the GitHub version?)
- Gamma level inputs
- Custom Price Lines

---

## 5. Open threads

1. **Scalping blueprint.** Done 16 Dec: phases 3–5 run as pre-registered; both systems fail OOT and the lockbox
   (`research/blueprint/results/phase3_5_summary.md`). Phase 6 (rulebook, signal indicators) not built.
2. **Indicator corrections from 4.4.** Done 16 Dec (Daily Floor Pivots, Expected Volatility, IB and Noon Curve
   notes). StatMap and Session Volume Profile already describe levels as distance markers.
3. **Tradovate ports**: 3 done, 33 picked.
4. **YouTube videos** (3 links, 11 Dec): blocked by the network policy; you said you'd sort access later.
5. **Data**: the 15-year set runs to 24 Nov (NQ) / 31 Jul (ES, GC) in most studies; the top-up to 9 Dec is only
   used by the pivots study. Refresh not wanted for now (16 Dec).
6. **Range breaks app, next batches.** Done: 15 Dec slots, clock horizons, takes high / low; 16 Dec retest-then-go,
   MFE timing, visits, high / low order, previous-range sweep, candle anatomy, range POC, FOMC / NFP days, ORB → IB
   (section 15); forming ranges at ¼ / ½ / ¾ (section 16, page `forming.html`; Pine indicator Forming Range Odds, 16 Dec). CPI days dropped (16 Dec).
7. **Public data.** Done 16 Dec: market data and the price files built from it moved to the private repo
   `nq-research-data` (clone into `research/data/`; see the README). This public repo was restarted with fresh
   history so old commits don't hold the data; the full history is in the private repo
   `nq-futures-stats-research-archive`. 15 forks made before then still hold copies; only a takedown request from
   the data's owner can remove those.

## 6. Organisation (done 15 Dec)

**Research repo**
- All branches merged into `main` through a pull request ([#2](https://github.com/TamaraKGreen/nq-futures-stats-research/pull/2)).
- `claude/magical-gates-y45lry` stays as the working branch for the Claude session that did this.
- `Vix and Volatility study/` → `research/volatility/`, `blueprint/` → `research/blueprint/`. Root-path code, run
  commands and docs were updated. Checks: blueprint unit tests pass (19); `vx_curve.py` re-run from its new place
  reproduces its committed results exactly; the pivots, range-break and session scripts find the moved data.
- The README's "What's in the repo" table now lists every study folder. Section 3 here is the index with verdicts.
- `requirements.txt` lists the packages individual studies need (numba, scikit-learn, lightgbm, shap, hmmlearn,
  pandas_market_calendars, scipy, pytest).

**Pine repo**
- 8 folders by group (4.1). `Vix and Volatility study/` became `Volatility and options/`.
- Deleted the identical `6 to 9 session & levels v2.txt` and 4 older extension-less copies (`confluence_suite`,
  `nq_stats_mapper`, `session_statmap`, `hourly_stats_levels`). `magic_hours` became `Magic Hours.txt` and
  `Expected Volatility .txt` became `Expected Volatility (original).txt`.
- The Session Odds generator now writes into `Sessions/`.
- Merged through [#1](https://github.com/TamaraKGreen/Pinescript-indicators-/pull/1).
- `claude/magical-gates-y45lry` stays in both repos as the working branch for the Claude session that did this.

**Still yours to do:**
- Delete the merged branches in GitHub (Branches page). The Claude session couldn't: its access only allows
  pushing to its own branch. All of these are fully contained in `main`:
  - research repo: `ccr-5d2040e9-8qh9a7`, `claude/peaceful-meitner-dvg3zh`, `claude/nq-scalping-strategy-ms77sk`
  - Pine repo: `ccr-5d2040e9-8qh9a7`, `ccr-f7fde479-ix8s7r`
- Pull the TradingView-only scripts you want to keep (4.5) into the Pine repo.
