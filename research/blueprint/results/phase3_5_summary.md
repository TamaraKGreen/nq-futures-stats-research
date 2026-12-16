# Phases 3–5: exits, meta-label, frozen out-of-sample tests (16 Dec 2026)

Rules fixed in PLAN §14–16 before any of these runs (commit 26ba0c6). Systems frozen at fd7e409, then run once on
OOT and once on the lockbox. Full output: [`phase3_exits.txt`](phase3_exits.txt), [`phase4_meta.txt`](phase4_meta.txt),
[`phase5_dev.txt`](phase5_dev.txt), [`phase5_oot.txt`](phase5_oot.txt), [`phase5_lockbox.txt`](phase5_lockbox.txt).

## Headline

**Neither system passes. The blueprint stops here: there's no validated system to write rules or signal indicators
for.** On the lockbox (NQ 2012–19) both systems do no better than the same trade taken in a random direction.

| System | Dev 2020–25 H1 | Dev hold-out (Jul 23 → Jul 25) | OOT (Jul 25 → Nov 26) | Lockbox 2012–19 (vol-scaled costs) |
|---|---|---|---|---|
| **C1** ORB continuation → EMA9 reclaim, 1.5R / 30 min | +3.81 pts, 439 trades, t 2.95 | +4.40, 150 trades, t 1.83 | **−1.80**, 78 trades | **−0.47**, 643 trades, 4/8 yrs + |
| C1 edge vs random direction | +3.87 (t 3.17) | +3.98 (t 1.73) | −0.49 (t −0.14) | −0.08 (t −0.26) |
| **C2** narrow-IB fade → EMA9/21 cross, 2R / 20 min | +5.26 pts, 97 trades | +0.76, 34 trades | **−4.75**, 20 trades | **−0.43**, 165 trades, 2/8 yrs + |
| C2 edge vs random direction | +6.13 (t 2.92) | +1.69 (t 0.46) | −4.34 (t −0.67) | +0.05 (t 0.10) |

Net points per trade after $6.50 round trip and 1-tick slippage (5 MNQ = $10 / point). Edge = trade minus the same
bracket on the same bar, long and short averaged.

## Why the Dev result didn't hold

- **Multiple testing.** 460 cells were tested across phases 2–3. The best of 460 tests with no edge at all would
  typically reach t ≈ 3.0. C1's t of 2.95–3.17 sits right at that bar. Deflated Sharpe: P = 0.04 (C1) and 0.56
  (C2), against a pass mark of 0.95. Phase 2b flagged this; the out-of-sample periods confirm it.
- **The edge vs a random direction vanishes outside Dev.** That's the part that would have been real information;
  costs alone don't explain the losses.
- **Fixed costs in a quieter market.** In 2012–19 the median stop was 5 points against 19.5 in Dev, so the 1.15-point
  friction ate a much bigger share. Scaling costs to volatility (PLAN §2) shrinks the loss but doesn't turn it
  positive.

## Phase 3: exits (Dev only)

45 exit variants per system (stop: structural / 0.05 ATR / 0.08 ATR; target: 1R, 1.5R, 2R, setup target, scale-out;
time stop: 10 / 20 / 30 min). Chosen on Dev to Jul 2023 and checked on the last two Dev years.

- **C1:** the original exit (structural stop, 1.5R, 30 min) ranked first. Hold-out +4.40 pts. Of the variants,
  structural stops beat ATR stops, and longer time stops beat shorter ones.
- **C2:** structural stop, 2R, 20 min ranked first on the fit years but scored only +0.76 on the 34 hold-out trades;
  the original IB-mid exit would have scored +3.71. The rule picks by fit years only, so C2 moved to 2R / 20 min.
- **Scale-out** (3 at 1R, 2 to the setup target, stop to break-even) was worse than a single 1.5R target for C1
  (+1.97 vs +3.81) and about the same for C2.

## Phase 4: meta-label filter (C1, Dev walk-forward)

A logistic model on 9 entry-time features was meant to skip the weakest third of trades. Out of fold (2022 → 2025 H1)
it **lowered** net per trade from +4.36 to +2.08 and total points from 1,251 to 430, so it was dropped. The only
feature with a steady sign across years: trades in the direction of the opening gap did better (coefficient
+0.21 to +0.37); wide opening ranges did worse.

## What's reusable

- `system/core.py`: candidate builder, exit variants (including scale-out), the direction-neutral control,
  vol-scaled costs. Unit tests in `tests/test_system.py`.
- The method: pre-registration, a random-direction control, a hold-out inside Dev, then OOT and a lockbox. Here it
  caught a Dev result that looked solid (6 of 6 years positive) before any money went on it.

## Phase 6

Not built. The plan's rulebook and Pine / NinjaScript signal indicators were for a system that passed. Coding stop
and target lines for one that failed out of sample would present untested entries as validated (PLAN change log,
16 Dec).
