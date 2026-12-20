# Optimiser grid: picked on Select (2020-2023), checked on Confirm (2024-01 to 2025-07)

Net = after $15 per round trip (commission + 1 tick slippage each side), 1 NQ contract.

## 15min: 428,544 settings with at least 100 Select trades and 30 Confirm trades

Default settings: Select 2701 trades $-191,770 PF 0.82 | Confirm 963 trades $+3,935 PF 1.01 

- Positive on Select after costs: 16.8%; on Confirm: 22.4%; on both: 1.6%
- Rank correlation of $ per trade, Select vs Confirm: -0.33
- Same, before costs: -0.33

What the optimiser picks (best on Select) and what happened next:

| Rank on Select | Settings | Select net | Select PF | Confirm net | Confirm PF |
|---|---|---|---|---|---|
| 1 | WT6_8+ADX14, k=32, vol=off, regime=off, adx=off, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+236,080 (1599) | 1.34 | $-38,095 (630) | 0.92 |
| 2 | RSI21+WT6_8, k=8, vol=off, regime=off, adx=20, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+214,810 (2102) | 1.21 | $+19,245 (817) | 1.03 |
| 3 | WT6_8+ADX14, k=16, vol=off, regime=off, adx=off, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+208,505 (2178) | 1.20 | $+84,210 (817) | 1.14 |
| 4 | WT10_11+WT6_8+CCI14+ADX14, k=8, vol=off, regime=off, adx=20, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+206,725 (1802) | 1.21 | $-36,625 (736) | 0.94 |
| 5 | WT10_11+ADX14, k=4, vol=off, regime=off, adx=off, ema200=off, kernel=smooth, exit=strict, stop/tp=none | $+204,255 (3253) | 1.14 | $+48,505 (1268) | 1.06 |
| 6 | WT10_11+WT6_8+CCI20, k=4, vol=off, regime=off, adx=20, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+198,120 (1742) | 1.20 | $-14,640 (717) | 0.98 |
| 7 | RSI14+WT10_11+CCI14, k=16, vol=off, regime=off, adx=20, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+197,545 (1256) | 1.47 | $-49,205 (498) | 0.83 |
| 8 | RSI9+WT10_11+WT6_8+ADX20, k=16, vol=off, regime=off, adx=20, ema200=off, kernel=smooth, exit=strict, stop/tp=none | $+195,035 (2515) | 1.22 | $-73,455 (984) | 0.86 |
| 9 | WT10_11+WT6_8, k=32, vol=off, regime=off, adx=off, ema200=off, kernel=smooth, exit=strict, stop/tp=none | $+194,965 (2436) | 1.23 | $-3,495 (969) | 0.99 |
| 10 | RSI14+RSI21+WT10_11+WT6_8+ADX20, k=4, vol=off, regime=off, adx=20, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+194,755 (1696) | 1.25 | $-20,645 (630) | 0.95 |

- top 10 on Select: average Select $+205,080, average Confirm $-8,420, 30% positive on Confirm
- top 100 on Select: average Select $+167,394, average Confirm $-19,506, 32% positive on Confirm
- top 1% on Select: average Select $+86,334, average Confirm $-33,868, 20% positive on Confirm
- Best profit factor on Select (300+ trades): RSI14+RSI9+RSI21+CCI14+ADX14, k=8, smooth, strict, none: Select 911 trades $+185,995 PF 1.58 | Confirm 346 trades $-68,860 PF 0.73

Does any single setting help on both periods? (median $ per trade across all settings with that value)

| Setting | Value | Select $/trade | Confirm $/trade |
|---|---|---|---|
| n_feats | 2 | -20.6 | -28.2 |
| n_feats | 3 | -22.1 | -28.6 |
| n_feats | 4 | -21.9 | -31.2 |
| n_feats | 5 | -22.4 | -30.9 |
| k | 4 | -23.4 | -24.4 |
| k | 8 | -21.2 | -28.5 |
| k | 16 | -17.3 | -34.9 |
| k | 32 | -25.5 | -33.3 |
| vol_filter | False | -16.4 | -35.2 |
| vol_filter | True | -30.0 | -24.7 |
| regime | -0.1 | -29.5 | -35.4 |
| regime | 0.1 | -28.3 | -33.1 |
| regime | off | -12.9 | -24.9 |
| adx_filter | 20 | -22.4 | -33.5 |
| adx_filter | off | -21.7 | -27.6 |
| ema200 | False | -30.4 | -17.8 |
| ema200 | True | -6.6 | -57.9 |
| kernel | off | -25.7 | -24.1 |
| kernel | rate | -23.9 | -21.2 |
| kernel | smooth | -8.8 | -57.9 |
| exit | dynamic | -33.2 | +2.7 |
| exit | strict | -18.0 | -40.0 |
| stop_tp | 1.5/3.0 | -19.2 | -38.1 |
| stop_tp | 2.0/2.0 | -22.2 | -17.1 |
| stop_tp | none | -25.5 | -38.3 |

| Feature included | Select $/trade | Confirm $/trade |
|---|---|---|
| ADX14 | -21.5 | -30.5 |
| ADX20 | -21.4 | -29.9 |
| CCI14 | -22.3 | -28.8 |
| CCI20 | -23.6 | -29.0 |
| RSI14 | -22.8 | -30.9 |
| RSI21 | -22.7 | -31.0 |
| RSI9 | -22.9 | -31.2 |
| WT10_11 | -20.8 | -31.3 |
| WT6_8 | -20.9 | -31.7 |
