# NQ RTH scalping system — research plan (pre-registration)

*Agreed 28 Nov 2026. This file is written **before** any test is run. Everything below — splits, definitions,
variant grids, pass criteria — is fixed now so results can't steer the design. Changes after testing starts get
logged at the bottom with a date and reason.*

Goal: a **systematic blueprint** (bias → entry → stop/target) for NQ intraday scalps, validated out of time, then
coded as a **TradingView (Pine v5) indicator** and a **NinjaTrader 8 (NinjaScript) indicator**.

---

## 1. Trading constraints

| Item | Rule |
|---|---|
| Instrument / size | MNQ, 5 contracts ($2/pt/contract → **$10 per NQ point**) |
| Entry window | RTH only: signals 09:31–15:44 ET; flat by 16:00 |
| Max hold | **30 minutes** (time stop), shorter time stops tested |
| Max stop / max target | **50 points** each; trades whose structural stop would exceed 50 pts are skipped, not capped |
| Costs | **$6.50 per round trip for the 5-lot = 0.65 pt** (to confirm, see §11) |
| Slippage | +1 tick (0.25 pt) on every market entry, stop exit and time exit; limit entries/targets fill only if price trades **through** by 1 tick |
| Fill order | 1-minute bars: if stop and target are both inside one bar, **stop first** (conservative) |

## 2. Data and splits

| Sample | Period | Sessions | Order flow | Status | Use |
|---|---|---|---|---|---|
| **Dev** | 2020-01-02 → 2025-07-09 | 1,427 | yes | open | all design, fitting, variant choice (walk-forward inside) |
| **OOT** | 2025-07-10 → 2026-11-24 | 357 | yes | **partly seen** (earlier iFVG and stats work scored Mar 25–Nov 26) | 2nd-tier check, run once per frozen system |
| **Lockbox** | NQ 2012-01-01 → 2019-12-31 | ~2,000 | **no** (OHLCV only) | **untouched** for entries | final check, run **once**, after OOT |

Rules
- Stats used as features/priors (level hit rates, IB/ORB width classes, range fill) are **recomputed on Dev only**.
  The repo's published tables used 2010–2026 and are not used as model inputs.
- Order-flow features can only be validated Dev → OOT. Any system that needs them is tested on the lockbox
  without them (or not at all, stated as such).
- **Volatility drift:** median RTH range was 30 pts in 2012, 71 in 2019, 184 in 2023. All distances (stops,
  targets, "near a level") are defined in **ATR units**, with the 50-pt cap applied on top. The lockbox is reported
  twice: (a) actual costs in points and (b) costs scaled to the same fraction of ATR as Dev, to separate "the edge
  exists" from "the edge paid after fixed costs in a low-volatility market".
- ATR = 14-session ATR of the **RTH** range (back-adjusted across rolls), known at 09:30.
- Excluded sessions: `partial_sess` days (holidays, early closes, outages) — as defined in the dataset.

## 3. Levels (all known at the moment of use, no lookahead)

| Level | Definition |
|---|---|
| PDH / PDL | prior **RTH** session high/low |
| PWH / PWL | prior week's high/low (Sun 18:00 → Fri 17:00) |
| Session highs/lows | Asia 18:00–02:00, London 02:00–08:00, overnight 18:00–09:30 (all ET) |
| RTH VWAP | session VWAP anchored 09:30 |
| Daily (Globex) VWAP | session VWAP anchored 18:00 (prior evening) |
| Weekly VWAP | anchored Sunday 18:00 |
| IB high / low | 09:30–10:29 high/low, **active only from 10:30** |
| Prev hour high/low | prior completed clock hour (ET) |
| Prev 4h high/low | prior completed 4h candle, anchored 18:00 (18, 22, 02, 06, 10, 14) |

"Near a level": the level lies inside the signal's FVG zone, or within **d × ATR** of the entry price.
Grid d ∈ {0.03, 0.06}. (≈ 5 / 11 pts at today's ATR.)

## 4. iFVG definition

- **FVG** on timeframe T (1m, 5m, 15m; 5m/15m bars clock-aligned): bullish if low[0] > high[−2], zone =
  (high[−2], low[0]); bearish mirror. Minimum size: 1 tick (variant: ≥ 0.02 × ATR).
- **Inversion (iFVG):** a bar on T **closes** through the far side of an unfilled FVG. Bearish FVG closed above →
  bullish iFVG; bullish FVG closed below → bearish iFVG. FVGs older than N bars of T expire (N = 60 on 1m, 24 on
  5m, 16 on 15m). Variant: inversion on a wick through (“traded through”) instead of a close.
- 5m/15m inversions are known only **when the 5m/15m bar closes**. Entries are always executed on 1m.

## 5. Layer 1 — Bias / context (fitted on Dev only)

Bias = **which level price reaches first / what kind of day this is**, not "up or down" (earlier work: direction
labels sit at 51–56% vs a ~53% base).

Labels (one model each):
- **B1 Level race, 09:30 → 11:00 and 11:00 → 16:00:** nearest level above vs nearest below (from §3) — which is hit first.
- **B2 Day type at 10:30:** RTH range ends > 1.0 × IB beyond IB (trend) vs rotation (stays within IB ± 0.5 × IB width).
- **B3 Hourly:** next clock hour takes the near vs far extreme of the prior hour (decision points 10:00–15:00).

Features (all known at decision time): open vs prior-day range and prior value area (quartiles), gap / ATR,
08:00 position in overnight range (thirds), overnight range / ATR, IB and 15-min ORB width / ATR, day and week range
fill percentiles, price vs RTH VWAP, daily (18:00) VWAP and weekly VWAP (in ATR), prior day type, day of week; Dev/OOT only: opening
30-min cumulative delta / volume.

Models, in order; each must beat the one above it on **walk-forward log-loss / Brier** to be kept:
1. Base rate + Dev conditional tables (the existing stats approach)
2. Regularised logistic regression
3. KNN (standardised features, ≤ 8 features, k ∈ {25, 50, 100}, distance-weighted)
4. Gaussian HMM on daily features (returns, range/ATR, overnight range/ATR), 2–3 states, **filtered** state
   probabilities only — used as a regime gate and as a feature
5. Gradient boosting (shallow trees) and a small MLP (1 hidden layer, ≤ 16 units, dropout/weight decay) — B3 only,
   where samples are ~6× more numerous

Walk-forward inside Dev: expanding window, yearly refits, 5-session purge/embargo between train and test.

## 6. Layer 2 — Entry families

Every family produces **candidate trades**; direction must agree with Layer 1 where the family says so.

| ID | Family | Trigger (1m execution) |
|---|---|---|
| E1 | iFVG at a level | 1m iFVG near a level (§3), direction of the inversion. Variants: TF of inversion {1m, 5m, 15m}; MTF confluence {none, 1m iFVG inside aligned 5m FVG, inside aligned 15m FVG}; entry {close of inversion bar, limit retest of the inverted zone within 10 bars} |
| E2 | Sweep & reclaim / CISD | price trades through a level by ≥ 1 tick then a 1m (variant 5m) close back on the other side within 5 bars; enter in the reclaim direction |
| E3 | Failed IB/ORB break | after 10:30, close outside IB then close back inside within N ∈ {5, 15} min; enter toward IB mid. Narrow-IB days only (IB < Dev 33rd pct of IB/ATR) and variant all days |
| E4 | VWAP trend pullback | B2 says trend (p > threshold) or HMM in trend state; price pulls back to VWAP (or ±0.5σ band) in trend direction and prints a 1m iFVG / engulfing in trend direction |
| E5 | Order-flow filter (Dev/OOT only) | applied to E1–E4: skip fades into a level when the 5 bars before the touch show aggressive delta toward the level in the top quintile (rule that held in both earlier periods) |
| E0 | Controls | same timing and direction rules with random entries (direction-matched) — every family is scored against this |

## 7. Layer 3 — Stops and targets

| Stop | Target | Time |
|---|---|---|
| S1 structural (beyond FVG zone / sweep extreme + 1 tick) | T1 fixed R ∈ {1.0, 1.5, 2.0} | time stop ∈ {10, 20, 30} min |
| S2 ATR: {0.05, 0.08} × ATR | T2 next level from §3 in trade direction | |
| | T3 **EV-optimal level**: argmax over levels of P(hit) × dist − (1 − P(hit)) × stop − costs, P from Layer 1 / Dev tables | |
| | T4 scale: 3 contracts at 1R, 2 run to T2 with stop to breakeven | |

All capped: stop ≤ 50 pts (else skip), target ≤ 50 pts (else capped at 50), hold ≤ 30 min.
Labels for the meta-model are the **triple-barrier** outcomes of these exits.

## 8. Layer 4 — Meta-label filter (ML)

A classifier (logistic → gradient boosting) predicts P(candidate trade hits target before stop/time) from Layer-1
probabilities, HMM state, level type, distance to the next level, time of day, iFVG size/ATR, (Dev/OOT) delta
features. Take only trades with P above a threshold chosen in Dev walk-forward. Purged walk-forward as in §5.

## 9. Variant budget, selection and pass criteria

- Max **≤ 48 variants per entry family** (entry × stop × target × time), ≤ 300 combinations in total.
  The total count tested is logged and used for the deflated Sharpe / multiple-testing haircut.
- Variant chosen per family on **Dev walk-forward** (last 2 Dev years out of fold), never on OOT.
- Then frozen → OOT once → lockbox once.

A system **passes** if all hold:

| Check | Dev (walk-forward folds) | OOT | Lockbox |
|---|---|---|---|
| Net pts/trade (after costs + slippage) | > 0, t ≥ 2.0 | > 0 | > 0 on vol-scaled costs; reported on actual costs |
| Profit factor | ≥ 1.15 | ≥ 1.05 | ≥ 1.05 (vol-scaled) |
| Beats random-entry control (E0) | yes, t ≥ 2 | yes | yes |
| Years positive | ≥ 4 of 6 | — | ≥ 5 of 8 |
| Frequency | ≥ 4 trades/month | — | — |
| Deflated Sharpe | > 0.95 probability | — | — |

Also reported: win %, avg R, max drawdown ($, 5 MNQ), worst day, trades/day, MAE/MFE, result by time of day and
by level type.

## 10. Phases

0. **Engine** — level builder, FVG/iFVG detector (1m/5m/15m), 1m fill simulator with the §1 rules, unit tests and
   chart spot-checks against TradingView for a handful of days. *(no results looked at)*
1. **Bias layer** — B1–B3, models 1–5, Dev walk-forward. Output: calibration plots, which features matter.
2. **Entries raw** — E1–E4 + E0 with a neutral exit (S1 / T1 1.5R / 30 min), with and without bias agreement.
3. **Exits** — S/T/time grid on the families that beat E0.
4. **Meta-label** — on the surviving families.
5. **Freeze → OOT → lockbox.** Results reported whatever they are.
6. **Blueprint + indicators** — written rulebook (pre-market checklist, bias read, entry triggers, exits, no-trade
   rules) and Pine v5 + NinjaScript indicators plotting levels, bias, iFVGs and signals with stop/target lines.
   Pine and NinjaScript signals are checked against the Python backtest on the same days.

## 11. Open items (defaults used unless changed)

1. **Costs:** $6.50 round trip assumed for the whole 5-lot (0.65 pt). If it is $6.50 *per contract*, costs are
   3.25 pts per trade — that changes which setups are viable.
2. **Session windows:** Asia 18:00–02:00 / London 02:00–08:00 as above.
3. **VWAP anchors:** both 09:30 RTH and 18:00 Globex daily VWAP are levels (confirmed).
4. **iFVG inversion:** candle close through (main) with wick-through as a variant.


## 12. Phase 2 specification (fixed 2026-11-28, before running phase 2)

Common to all families
- Signal known at a 1m bar close; entry bar = next 1m bar, which must open 09:31-15:44. **One position at a time per
  variant** (signals while a trade is open are skipped).
- Neutral exit: structural stop (below/above the family's structure + 1 tick, **floored at 0.02 x ATR**), target
  **1.5R**, time stop 30 min, all §1 caps. E3 also gets its natural target (IB mid) as a variant.
- Control (E0), **revised during phase 2**: (a) primary, direction-neutral: same bar as the real fill, same bracket,
  mean of a long and a short market entry; edge = net - control, paired t. (b) timing: 10 random same-side entries in
  the 60 min AFTER the fill. The original +/-60 min window was dropped: entries before the signal ride the move that
  creates the signal (lookahead).

| Family | Variants (count) |
|---|---|
| E1 iFVG at a level | inversion TF {1m, 5m, 15m}; 1m only: confluence {none, inside live aligned 5m FVG, inside live aligned 15m FVG} (stop beyond the higher-TF zone when confluence is used); entry {market, limit at the inverted zone edge within 10 bars}; near d {0.03, 0.06} ATR (20) |
| E2 sweep & reclaim | TF {1m, 5m}; entry {market, limit at the level within 10 bars}; each level once per side per session; stop beyond the sweep extreme (4) |
| E3 failed IB break | N {5, 15} min; gate {narrow IB (< Dev 33rd pct of IB/ATR), all days}; target {1.5R, IB mid}; first failure per side per session; stop beyond the break extreme (8) |
| E4 VWAP pullback (ungated) | anchor {RTH VWAP, daily 18:00 VWAP}; trend = last 30 closes on one side of the VWAP; pullback = low/high within 0.02 ATR of VWAP; trigger within 10 bars {1m iFVG in trend direction, engulfing bar}; stop beyond pullback extreme (4) |

Filters, applied to every variant above and reported separately
- **A1 nearer-level agreement:** trade toward the nearer level - geometric P(trade-direction level first) >= 0.6.
- **A2 hourly agreement:** at the hour's start the B3 logistic model gives P(near extreme taken) >= 0.75 and the trade
  points to that untaken near extreme (2022-2025 only: walk-forward predictions exist from 2022).
- **E5 order flow:** skip if delta / volume over the 5 bars before entry is in the Dev quintile most against the trade.

Promotion to phase 3: edge vs control t >= 2.0 on full Dev **and** net pts/trade > 0 in both Dev halves
(2020-01 -> 2022-09 and 2022-10 -> 2025-07).

## 13. Phase 2b specification — setup x trigger grid (fixed 2026-11-28, before running)

Setup = where and which way (from the stats, thresholds recomputed on Dev). Trigger = when, only in the setup's
direction while the setup is active. First trigger per setup instance per session. Entry at the next 1m open
(09:31-15:44). Narrow = below the Dev 33rd percentile of width / ATR.

| Setup | Activates | Direction | Ends (no more entries) | Setup target |
|---|---|---|---|---|
| S1 ORB continuation | first 1m close beyond the 09:30-09:44 range, 09:45-10:59 | with the break | close back inside ORB, or 11:00 | ORB edge + 1 x ORB width |
| S2 ORB failure (narrow ORB) | after a break, close back inside within 15 min | fade | close beyond the broken edge again, or 11:00 | opposite ORB edge |
| S3 IB continuation (narrow IB) | first close beyond IB, 10:30-15:44 | with the break | close back inside IB, or 15:45 | IB edge + 0.5 x IB width |
| S4 IB fade (narrow IB) | after a break, close back inside within 15 min | fade | close beyond the broken edge again, or 15:45 | IB mid |
| S5 prior-day magnet | 09:30, RTH open inside prior range | toward PDH if open in upper half, PDL if lower | target touched, or 15:45 | PDH / PDL |
| S6 8am third | 09:30, 08:00 open in top / bottom third of 18:00-07:59 range | toward ONH / ONL | target touched, or 11:00 | ONH / ONL |
| S7 hour magnet | 09:30 (9:00 hour) and 10:00 | toward the prior hour's near extreme (hour open's half) | target touched, or end of hour | prior hour high / low |

Triggers (1m unless stated; long versions shown, short mirrored)
T0 none (enter on activation) · T1 stochastic(14,3,3) %K crosses up through 20 (1m) · T2 same on 5m (known at the 5m
close) · T3 close crosses above EMA9 · T4 EMA9 crosses above EMA21 · T5 Supertrend(10,3) flips up (1m) · T6 same on 3m ·
T7 RSI(2) crosses back above 10 · T8 1m bullish iFVG · T9 1m bullish iFVG inside a live aligned 5m FVG ·
T10 bullish engulfing or pin bar (lower wick >= 2 x body and >= 60% of range, close in top third).

Exits: stop = extreme of the last 10 1m bars up to the trigger bar +/- 1 tick (floor 0.02 ATR, skip if > 50 pts);
target {setup target, 1.5R}; 30-min / 50-pt caps.
Comparison only (never used for selection): S1 and S3 with no target, held to 11:00 and to 15:59 (stop only).

Grid: 7 setups x 11 triggers x 2 targets = 154 cells. Control: direction-neutral (same bar, same bracket, long/short
mean). Each trigger is also compared with T0 within its setup.

Pass: full-Dev edge t >= 3.0, net > 0 in both Dev halves, and the setup's walk-forward choice (best trigger x target
picked on prior years, scored on the next year, 2022-2025) net > 0.

## 14. Phase 3 specification: exits (fixed 2026-12-16, before running)

Candidates (the two cells that passed §13; entry rule unchanged):
- **C1** S1 ORB continuation → T3 close back across EMA9 (1m), in the break direction, 09:45-10:59.
- **C2** S4 IB fade (narrow IB, < Dev 33rd pct of IB/ATR) → T4 EMA9/21 cross (1m), toward IB mid, 10:30-15:44.

Grid per candidate, 3 × 5 × 3 = **45 variants** (90 in all):

| Stop | Target | Time stop |
|---|---|---|
| structural: 10-bar extreme ± 1 tick, floor 0.02 ATR (the §13 stop) | 1.0R | 10 min |
| 0.05 × ATR from the fill | 1.5R | 20 min |
| 0.08 × ATR from the fill | 2.0R | 30 min |
| | setup target (C1 ORB edge ± 1 ORB width; C2 IB mid) | |
| | scale: 3 of 5 contracts at 1R, 2 at the setup target; stop to break-even once 1R fills | |

Dropped from §7, with reasons: T2 "next level" (C2's setup target already is a level; C1's isn't, and a "first
level beyond x R" rule was never defined); T3 "EV-optimal level" (phase 1 found no level-race model better than
geometry, so the P(hit) it needs doesn't exist). All §1 caps, costs and fill rules unchanged. Scale-out: the $6.50 round
trip is charged once for the 5-lot; slippage per contract on market exits.

Selection, Dev only (§9 "last 2 Dev years out of fold"): **fit** = Dev sessions to 2023-07-09, **hold-out** =
2023-07-10 → 2025-07-09. Per candidate, pick the variant with the highest **total net points in fit** (needs ≥ 30 fit
trades). Keep it if its hold-out net/trade > 0; otherwise fall back to the §13 exit (C1: structural / 1.5R / 30 min;
C2: structural / IB mid / 30 min). The full-Dev grid is reported but not used to choose.
Running count of cells tested: 216 (phase 2) + 154 (2b) + 90 = **460**.

## 15. Phase 4 specification: meta-label filter (fixed 2026-12-16, before running)

- C1 only. C2 has ≈ 90 Dev trades, too few to fit and test a classifier; it goes to phase 5 unfiltered.
- Label: the trade's net > 0 under the exit frozen in phase 3.
- Features, all known at the signal bar's close: minutes since 09:30; ORB width / ATR; stop distance / ATR; minutes
  from the ORB break to the signal; gap (RTH open − prior RTH close) / ATR, signed by trade side; overnight range /
  ATR; entry vs RTH VWAP / ATR, signed; entry vs daily (18:00) VWAP / ATR, signed; 5-bar move into the signal / ATR,
  signed. No order-flow features, so the filter can also run on the lockbox.
- Model: logistic regression, standardised, L2 (C = 1). Walk-forward: test years 2022, 2023, 2024, 2025 H1; train on
  all earlier Dev trades with a 5-session embargo.
- Rule: skip a trade when its predicted P is below the **33rd percentile of the training set's own predictions**.
  Trades are re-simulated after filtering (one position at a time).
- Keep the filter only if, over the out-of-fold years together, filtered beats unfiltered on **both** net/trade and
  total net points, and still gives ≥ 4 trades / month. Otherwise C1 goes to phase 5 unfiltered.

## 16. Phase 5 specification: freeze → OOT → lockbox (fixed 2026-12-16, before running)

- Frozen before any OOT run: the code commit, the narrow-IB threshold (Dev value) and the phase 3/4 choices,
  recorded in the change log.
- **OOT** = 2025-07-10 → 2026-11-24 as in §2 (the later top-up to 9 Dec is not used). Run once.
- **Lockbox** = NQ 2012-01-01 → 2019-12-31, run once, after OOT, whatever the OOT result. Reported on actual costs and
  on **vol-scaled costs**: commission and every slippage tick multiplied by (session ATR at 09:30 / median Dev ATR).
- Pass/fail per system by the §9 table (Dev column from the phase 3 hold-out; "beats control" = the direction-neutral
  control of §12, paired t). Deflated Sharpe on Dev with 460 trials. Results reported whatever they are.

## Change log

| Date | Change | Reason |
|---|---|---|
| 2026-11-28 | Plan created | — |
| 2026-11-28 | Defaults in §11 confirmed; added daily VWAP anchored 18:00 alongside RTH VWAP | User request, before any test |
| 2026-11-28 | Phase 1 done (results/phase1_summary.md). Added B2-ATR robustness label (extension in ATR units) after finding the IB-width label is mostly mechanical | Honest reading of B2; added after seeing results, reported as such |
| 2026-11-28 | §12 phase 2 spec: bias agreement redefined (A1/A2) and E4 ungated, per phase 1 findings; 0.02 ATR stop floor; one position at a time | Before phase 2 was run |
| 2026-11-28 | Phase 2 control replaced (see §12): the +/-60 min random-entry control looked ahead (pre-signal entries capture the move that forms the signal). First run aborted; its edge numbers discarded. Net-after-cost results were unaffected | Bug in control design found mid-run |
| 2026-11-28 | §13 phase 2b setup x trigger grid added (user request: indicators as entry triggers inside ORB / IB / level setups); 30-min rule kept, longer holds as comparison only | Before phase 2b was run |
| 2026-12-16 | §14-16 phase 3-5 specs added; T2 / T3 exits dropped (reasons in §14) | Before phase 3 was run |
| 2026-12-16 | Phase 3-4 done (Dev only). Frozen at commit fd7e409: C1 structural / 1.5R / 30 min, no meta filter; C2 structural / 2R / 20 min; narrow IB < 0.4478 ATR | Freeze before OOT |
| 2026-12-16 | Phase 5 Dev report fixed after its first run (systems unchanged): years-positive check uses full Dev (§9), not the 3-year hold-out; deflated-Sharpe trial variance from cells with ≥ 100 trades (tiny cells inflated it); simple max-t bar added. Both systems fail the Dev column either way | Reporting bugs |
| 2026-12-16 | Phase 5 run once each on OOT and the lockbox: both systems fail every column (results/phase3_5_summary.md). Phase 6 not built: no system passed, and signal indicators for a failed system would present untested entries as validated | Result |
