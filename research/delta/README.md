# Session delta test (TradingView footprint, 1h NQ)

`session_delta_test.pine` runs on `CME_MINI:NQ1!` 1h with `request.footprint()` (Pine v6, Premium/Ultimate).
1h footprint history starts 2023-01-02, so sessions (Asia 19-02, London 02-08, NY AM 08-12, NY PM 12-17, all hour
aligned) get exact buy - sell delta. Input `period`: 0 = 2023-01-01 -> 2025-07-09 (discovery), 1 = 2025-07-10 ->
2026-11-24 (OOT). 2010-2022 dev has no footprint data.

`session_delta_counts.json` = [period 0, period 1], 64 counts each: index ((S * 4 + state) * 4 + k), S = earlier session
(0 Asia .. 3 NY PM, next session = S + 1, NY PM -> next Asia), state = up * 2 + (delta > 0), k = 0 n, 1 next closes up,
2 next takes S high, 3 next takes S low. Consecutive sessions only (no weekend pairs), doji / zero-delta sessions dropped.

## Result (2026-12-04)
- Delta agrees with session direction ~80% of the time, so mostly it repeats price.
- Only NY AM -> NY PM holds up in both periods (same direction in all four take-high / take-low cells):
  | NY AM was | NY PM outcome | delta agrees | delta diverges | (discovery / OOT) |
  |---|---|---|---|---|
  | up | takes NY AM high | 72% / 69% | 45% / 48% | p 0.000 / 0.038 |
  | up | takes NY AM low | 16% / 11% | 35% / 23% | p 0.002 / 0.137 |
  | down | takes NY AM low | 67% / 59% | 45% / 42% | p 0.001 / 0.109 |
  | down | takes NY AM high | 20% / 14% | 39% / 16% | p 0.002 / 0.782 |
- London down + positive delta -> NY AM takes London high 72% vs 48% in discovery (p 0.001), OOT 58% vs 48% (p 0.38): not confirmed.
- Asia -> London and NY PM -> Asia: nothing survives.
- 24 comparisons per period; divergent groups are small (OOT n 24-33).

## Re-run check (2026-12-04, later the same day)
Same script, same symbol / timeframe. Discovery counts came back identical. OOT: 28 of 64 cells moved by 1-2 sessions
(`session_delta_counts_rerun.json`), so TradingView's footprint / bar history shifts slightly between pulls. Conclusions
unchanged: NY AM up + delta agrees -> NY PM takes the NY AM high 72% / 69% vs 45% / 47% when delta diverges (OOT p 0.022);
the other NY AM cells keep their direction but do not reach p < 0.05 in OOT. Among the 24 OOT comparisons, the only other
p < 0.05 ones (London up -> NY AM takes London low, 49% vs 76%; NY AM down -> NY PM closes up, 56% vs 35%) were not
significant in discovery, so they are not counted. Delta agrees with session direction 80.9% (discovery) / 82.7% (OOT).

## TradingView volume vs the repo's NQ feed (2026-12-04)
Daily `CME_MINI:NQ1!` volume and footprint buy / sell (TradingView, 1D) vs daily sums of
`nq_1min_2020_2026_oot.parquet`, 2026-01-05 -> 2026-11-24 (224 sessions; the repo's partial sessions are skipped).
- Total volume: TradingView is a steady ~+1.5% to +3% above the repo feed on normal days. Big gaps only on roll weeks
  (Mar 13-20, Jun 11-17, Sep 10-17: TradingView's NQ1! switches contract on a different day than the repo's front month)
  and a few holiday-adjacent sessions (e.g. 2026-01-20 +25%, 2026-02-17 +17%). So volume is reliable, with a small constant offset.
- Delta: daily TradingView footprint delta vs the repo feed correlates 0.61 (Jan-Apr, aggressor-classified csv rows) and
  0.64 (May-Nov, NinjaTrader up/down-tick rows); same sign on 63% / 70% of days. TradingView's buy share averages 51.2% vs
  50.0%, so it leans ~1 point to buyers. The repo's two sources agree with each other at 0.97 (README in research/data),
  so TradingView's classification is the odd one out: use its delta as a rough lean, not an exact number.
- Method: a Pine script with the repo's daily totals embedded, matched on trading date and run through the TradingView
  MCP on 1D bars (only volume and buy / sell come from TradingView).
