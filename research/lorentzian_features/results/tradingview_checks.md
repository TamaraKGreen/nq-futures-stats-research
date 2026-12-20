# TradingView checks of the indicator as shipped (2026-12-20)

Strategy wrapper: `lc_strategy.pine` (free-script logic, default 5 features, 1 NQ contract,
orders filled at next bar open). Margin set to 0 so the $100k account can hold a contract.
"Costs" = $2.50 per side commission + 1 tick slippage per side (~$15 per round trip).

## As shipped (model only runs on the last 2000 bars of the chart)
| TF | Trades | Period | Net, no cost | Net, with costs | PF |
|---|---|---|---|---|---|
| 5m | 64 | 2026-12-09 → 12-18 (about 1.5 weeks) | +$6,205 | +$5,245 | 1.21 / 1.17 |
Buy-and-hold over the chart span: +$27,860. 64 trades is too few to tell anything.

## Rolling window (same model, run on every bar, so you get a long history)
| TF | Trades | Period | Net, no cost | PF | Buy & hold |
|---|---|---|---|---|---|
| 5m | 579 | 2026-09 → 12 | −$5,315 | 0.98 | −$24,355 |
| 15m | 570 | 2026-03 → 12 | −$6,580 | 0.98 | +$69,485 |
| 1h | 646 | 2023-05 → 2026-12 | −$17,675 | 0.97 | +$300,955 |
Costs would subtract roughly $8.5k–$9.7k more from each.

## Optimiser-style: pick settings on an early period, then run them on a later one (1h, no costs)
| Settings | 2021-05 → 2024-06 (in-sample) | 2024-10 → 2026-12 (unseen) |
|---|---|---|
| Defaults (strict 4-bar exit) | +$62,375, PF 1.16, 556 trades | −$17,905, PF 0.96, 386 trades |
| Dynamic exits ON (the in-sample "winner") | **+$187,225, PF 1.36**, 558 trades | **−$825, PF 1.00**, 385 trades (≈ −$6.6k after costs) |

The in-sample winner looks like a strong system. On the next 2+ years it broke even before costs.
That gap is the optimiser effect: choose the best of several settings on history you have already seen.
