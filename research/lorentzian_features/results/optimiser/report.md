# Optimiser grid: picked on Select (2020-2023), checked on Confirm (2024-01 to 2025-07)

Net = after $15 per round trip (commission + 1 tick slippage each side), 1 NQ contract.

## 1h: 428,389 settings with at least 100 Select trades and 30 Confirm trades

Default settings: Select 642 trades $+41,395 PF 1.09 | Confirm 272 trades $+12,795 PF 1.05 

- Positive on Select after costs: 61.6%; on Confirm: 59.9%; on both: 41.6%
- Rank correlation of $ per trade, Select vs Confirm: +0.31
- Same, before costs: +0.31

What the optimiser picks (best on Select) and what happened next:

| Rank on Select | Settings | Select net | Select PF | Confirm net | Confirm PF |
|---|---|---|---|---|---|
| 1 | RSI14+RSI9+WT10_11+WT6_8+ADX14, k=8, vol=on, regime=off, adx=off, ema200=off, kernel=off, exit=dynamic, stop/tp=none | $+216,560 (1608) | 1.18 | $-10,025 (650) | 0.99 |
| 2 | RSI14+WT6_8, k=32, vol=on, regime=off, adx=off, ema200=off, kernel=off, exit=dynamic, stop/tp=none | $+214,925 (1089) | 1.24 | $-12,850 (453) | 0.98 |
| 3 | RSI14+RSI21+ADX14, k=4, vol=off, regime=off, adx=off, ema200=on, kernel=rate, exit=strict, stop/tp=none | $+212,220 (399) | 2.08 | $-27,660 (126) | 0.83 |
| 4 | RSI9+RSI21+ADX20+ADX14, k=32, vol=on, regime=off, adx=off, ema200=off, kernel=off, exit=dynamic, stop/tp=none | $+207,540 (695) | 1.37 | $-3,355 (251) | 0.99 |
| 5 | RSI9+RSI21+ADX20+ADX14, k=32, vol=on, regime=0.1, adx=off, ema200=off, kernel=off, exit=dynamic, stop/tp=none | $+201,735 (419) | 1.52 | $+7,775 (167) | 1.03 |
| 6 | RSI9+RSI21+WT10_11+ADX20+ADX14, k=32, vol=off, regime=off, adx=off, ema200=off, kernel=off, exit=dynamic, stop/tp=none | $+201,285 (1106) | 1.25 | $+51,680 (429) | 1.11 |
| 7 | RSI9+RSI21+ADX20+ADX14, k=32, vol=on, regime=-0.1, adx=off, ema200=off, kernel=off, exit=dynamic, stop/tp=none | $+198,640 (457) | 1.49 | $+16,460 (183) | 1.06 |
| 8 | RSI9+RSI21+ADX14, k=4, vol=off, regime=off, adx=off, ema200=on, kernel=rate, exit=strict, stop/tp=none | $+195,680 (449) | 1.83 | $-26,100 (149) | 0.87 |
| 9 | RSI14+RSI21+ADX14, k=8, vol=off, regime=off, adx=off, ema200=on, kernel=rate, exit=strict, stop/tp=none | $+193,710 (434) | 1.83 | $-12,480 (144) | 0.93 |
| 10 | RSI21+WT6_8+CCI20+ADX14, k=32, vol=off, regime=off, adx=off, ema200=off, kernel=off, exit=dynamic, stop/tp=none | $+193,245 (1383) | 1.20 | $+20,630 (603) | 1.04 |

- top 10 on Select: average Select $+203,554, average Confirm $+408, 40% positive on Confirm
- top 100 on Select: average Select $+179,998, average Confirm $+29,388, 82% positive on Confirm
- top 1% on Select: average Select $+133,688, average Confirm $+36,320, 79% positive on Confirm
- Best profit factor on Select (300+ trades): RSI14+RSI21, k=32, off, strict, none: Select 368 trades $+159,960 PF 2.09 | Confirm 179 trades $+13,970 PF 1.09

Does any single setting help on both periods? (median $ per trade across all settings with that value)

| Setting | Value | Select $/trade | Confirm $/trade |
|---|---|---|---|
| n_feats | 2 | +28.0 | +33.4 |
| n_feats | 3 | +29.6 | +34.6 |
| n_feats | 4 | +30.2 | +35.8 |
| n_feats | 5 | +28.5 | +36.8 |
| k | 4 | +22.1 | +18.2 |
| k | 8 | +22.7 | +25.9 |
| k | 16 | +31.0 | +56.2 |
| k | 32 | +40.3 | +43.5 |
| vol_filter | False | +2.5 | +4.6 |
| vol_filter | True | +67.6 | +72.3 |
| regime | -0.1 | +54.2 | +79.1 |
| regime | 0.1 | +77.1 | +22.3 |
| regime | off | -20.3 | +9.7 |
| adx_filter | 20 | +27.2 | +22.8 |
| adx_filter | off | +31.0 | +46.0 |
| ema200 | False | +0.8 | +17.9 |
| ema200 | True | +121.5 | +81.0 |
| kernel | off | +35.3 | +47.9 |
| kernel | rate | +33.8 | +53.8 |
| kernel | smooth | +7.9 | -26.6 |
| exit | dynamic | +5.1 | +10.9 |
| exit | strict | +39.0 | +44.1 |
| stop_tp | 1.5/3.0 | +23.3 | -5.6 |
| stop_tp | 2.0/2.0 | +5.9 | +59.4 |
| stop_tp | none | +68.8 | +52.2 |

| Feature included | Select $/trade | Confirm $/trade |
|---|---|---|
| ADX14 | +33.6 | +26.6 |
| ADX20 | +32.4 | +30.3 |
| CCI14 | +20.2 | +43.3 |
| CCI20 | +24.9 | +51.8 |
| RSI14 | +41.7 | +44.1 |
| RSI21 | +43.1 | +44.1 |
| RSI9 | +38.4 | +44.1 |
| WT10_11 | +15.4 | +21.5 |
| WT6_8 | +13.6 | +16.9 |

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

## 5min: 428,544 settings with at least 100 Select trades and 30 Confirm trades

Default settings: Select 8243 trades $-178,975 PF 0.88 | Confirm 3087 trades $-75,990 PF 0.89 

- Positive on Select after costs: 1.0%; on Confirm: 18.3%; on both: 0.6%
- Rank correlation of $ per trade, Select vs Confirm: +0.13
- Same, before costs: +0.13

What the optimiser picks (best on Select) and what happened next:

| Rank on Select | Settings | Select net | Select PF | Confirm net | Confirm PF |
|---|---|---|---|---|---|
| 1 | ADX20+ADX14, k=32, vol=on, regime=off, adx=off, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+114,885 (3163) | 1.15 | $-10,320 (1087) | 0.97 |
| 2 | CCI20+ADX14, k=4, vol=off, regime=off, adx=off, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+105,185 (3527) | 1.09 | $+50,975 (1471) | 1.08 |
| 3 | RSI21+WT6_8+ADX20+ADX14, k=4, vol=on, regime=-0.1, adx=20, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+93,060 (2550) | 1.16 | $+10,360 (869) | 1.04 |
| 4 | WT10_11+WT6_8+ADX14, k=32, vol=on, regime=off, adx=off, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+90,290 (4814) | 1.09 | $-1,615 (1934) | 1.00 |
| 5 | ADX20+ADX14, k=32, vol=on, regime=off, adx=off, ema200=on, kernel=off, exit=strict, stop/tp=none | $+89,925 (4803) | 1.09 | $-56,650 (1632) | 0.88 |
| 6 | RSI21+WT6_8+ADX20+ADX14, k=4, vol=on, regime=-0.1, adx=20, ema200=on, kernel=rate, exit=strict, stop/tp=none | $+86,460 (3272) | 1.12 | $+22,850 (1145) | 1.07 |
| 7 | WT10_11+ADX20, k=32, vol=on, regime=off, adx=off, ema200=on, kernel=smooth, exit=strict, stop/tp=none | $+85,535 (4832) | 1.08 | $-23,350 (1904) | 0.96 |
| 8 | ADX20+ADX14, k=32, vol=off, regime=0.1, adx=off, ema200=on, kernel=off, exit=strict, stop/tp=none | $+83,155 (3477) | 1.10 | $-57,335 (1138) | 0.84 |
| 9 | RSI21+WT6_8+ADX20+ADX14, k=4, vol=on, regime=-0.1, adx=20, ema200=on, kernel=off, exit=strict, stop/tp=none | $+83,040 (3582) | 1.11 | $+20,195 (1236) | 1.06 |
| 10 | ADX20+ADX14, k=32, vol=on, regime=off, adx=20, ema200=on, kernel=off, exit=strict, stop/tp=none | $+82,290 (3754) | 1.10 | $-24,050 (1246) | 0.94 |

- top 10 on Select: average Select $+91,382, average Confirm $-6,894, 40% positive on Confirm
- top 100 on Select: average Select $+61,102, average Confirm $+2,406, 50% positive on Confirm
- top 1% on Select: average Select $+12,165, average Confirm $+3,087, 63% positive on Confirm
- Best profit factor on Select (300+ trades): ADX20+ADX14, k=4, smooth, strict, none: Select 1642 trades $+79,235 PF 1.19 | Confirm 619 trades $+106,825 PF 1.62

Does any single setting help on both periods? (median $ per trade across all settings with that value)

| Setting | Value | Select $/trade | Confirm $/trade |
|---|---|---|---|
| n_feats | 2 | -16.7 | -13.4 |
| n_feats | 3 | -17.0 | -13.0 |
| n_feats | 4 | -17.3 | -13.1 |
| n_feats | 5 | -17.2 | -13.5 |
| k | 4 | -17.0 | -17.3 |
| k | 8 | -16.8 | -14.7 |
| k | 16 | -17.3 | -10.3 |
| k | 32 | -17.4 | -10.7 |
| vol_filter | False | -15.8 | -14.2 |
| vol_filter | True | -19.0 | -11.9 |
| regime | -0.1 | -16.5 | -15.5 |
| regime | 0.1 | -19.8 | -10.6 |
| regime | off | -15.9 | -13.5 |
| adx_filter | 20 | -16.3 | -8.3 |
| adx_filter | off | -18.0 | -16.5 |
| ema200 | False | -17.5 | -13.8 |
| ema200 | True | -16.2 | -11.7 |
| kernel | off | -16.5 | -13.3 |
| kernel | rate | -16.7 | -11.5 |
| kernel | smooth | -19.3 | -16.9 |
| exit | dynamic | -19.6 | -14.7 |
| exit | strict | -16.0 | -12.7 |
| stop_tp | 1.5/3.0 | -15.0 | -15.1 |
| stop_tp | 2.0/2.0 | -16.9 | -15.8 |
| stop_tp | none | -19.9 | -7.4 |

| Feature included | Select $/trade | Confirm $/trade |
|---|---|---|
| ADX14 | -16.8 | -12.9 |
| ADX20 | -17.0 | -12.9 |
| CCI14 | -17.3 | -13.3 |
| CCI20 | -17.3 | -13.3 |
| RSI14 | -17.1 | -12.8 |
| RSI21 | -17.1 | -13.3 |
| RSI9 | -17.1 | -12.7 |
| WT10_11 | -17.3 | -13.4 |
| WT6_8 | -17.4 | -14.7 |
