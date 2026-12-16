# Prior initial balance: today's IB when the open is inside yesterday's IB

**Question:** when today's RTH opens inside the prior day's initial balance (IB, first 60 minutes of RTH), what do the
IB stats look like? Which IB extreme is printed first, which side breaks first after the IB, how often both break,
where the day closes, and how often the prior IB high / low gets traded. Split by filters: today's IB vs the prior
IB, today's IB vs the prior RTH value area, the open vs that value area, ATR regime, VIX band and IB width.
NQ 2010, ES 2011 and GC 2013 onwards, all to 9 Dec 2026, 1-minute data. Descriptive stats only.

Run: `python3 research/ib_prior/build.py` then `python3 research/ib_prior/summarise.py`.
Tables: `results/cells.csv` (every cell), `results/report.txt` (readable). The per-day file
`research/output/ib_prior/days_<sym>.parquet` contains prices and is git-ignored.

## Definitions

- RTH: NQ / ES 09:30–16:00, GC 08:20–13:30 New York. IB = first 60 minutes. "After the IB" = IB end to the RTH close.
- Days: consecutive RTH days only, no roll day or the day after, no partial days. NQ 3,821, ES 3,485, GC 3,061;
  opens inside the prior IB: NQ 1,148 (30%), ES 960 (28%), GC 810 (26%).
- **High first:** the IB high printed before the IB low (1-minute bars; same-bar days left out).
- **First break:** first bar after the IB to trade one tick beyond the IB high or low. "None" = neither by the close.
- **Random walk:** the real path after the IB with its direction removed (half the real path, half its mirror
  image about the IB close). Same distances, time and volatility. It is the yardstick for every break rate.
- **Today's IB vs prior IB:** higher (H and L both above the prior's, overlapping), lower, inside, outside;
  above / below with no overlap cannot occur when the open is inside the prior IB.
- **IB vs value area:** prior RTH 70% volume value area. Today's IB above / below it, overlapping VAH / VAL,
  inside it, or engulfing it.
- **ATR regime:** 14-day average range %, ranked against the last 250 days, cut into thirds. **VIX:** prior
  close, <15 / 15–20 / 20–30 / ≥30. **IB width:** today's IB ÷ median of the last 20, narrow <0.75×, wide ≥1.25×.

## Findings

1. **Opening inside the prior IB changes nothing about direction.** On those days the IB high comes first
   50% (NQ 49.7, ES 50.2, GC 49.7). The first break after the IB is up 51 / 51 / 47%, against 51 / 51 / 49% for
   the random walk. Both sides break 22 / 29 / 26% (walk 22 / 28 / 27). No break 5 / 2 / 6%. The same holds for
   all days and for opens outside the prior IB.
2. **Where in the prior IB it opens sets which prior extreme gets traded.** Open in the upper half: the prior
   IB high is traded after the IB 69 / 72 / 64% of days, the prior low 42 / 43 / 39%. Open in the lower half:
   prior low 66 / 70 / 68%, prior high 40 / 44 / 44%. (No random-walk baseline for these; they are distance
   counts.) The first break side still matches the walk in both halves.
3. **The filters that "work" are the IB describing itself.** If today's IB ends up higher than the prior IB, the
   low came first on 72–80% of days (high first 20 / 28 / 26%); lower IB, high first 77 / 75 / 76%. Same with
   the value area: IB above the VA, high first 11–28%; below it, 71–80%. These are not forecasts; the IB's own
   shape decides them. What follows the IB is not: higher-IB days break up first 66 / 64 / 56% and the walk gets
   63.5 / 62 / 55, because the IB close sits nearer the high.
4. **Two-way: open half × IB relation.** The extremes come from the same geometry. NQ opening in the upper half
   with a lower IB: high first 95%, prior low traded 90%. Opening in the lower half with a higher IB: high first
   5%, prior high traded 91%. ES 82% / 9%, GC 94% / 6%.
5. **IB width sets "both sides" and "no break", and the walk matches.** Narrow IBs break both sides 38 / 42 / 41%
   (walk 37 / 40 / 42); wide IBs 9 / 17 / 8% with no break on 10 / 4 / 17% of days. A wide IB means the day's
   range is mostly done, a narrow one leaves room both ways.
6. **Volatility regime and VIX move little.** On inside-open days, high-first and first-break rates stay within
   about ±7 points of 50% across ATR thirds and VIX bands, and within ±3 of the walk except small or noisy cells
   (GC VIX 20–30: up first 40% vs walk 47%, n 178, t −2.7). Higher volatility does raise "both sides"
   (NQ 20% low ATR, 28% high) but the walk rises with it.
7. **Nothing survives the multiple-test bar.** Of 271 cells with at least 30 days, none has a first-break gap
   over 3 t (largest 2.9: NQ outside-open, lower IB, up first 63% vs 58%). For both sides broken, 5 cells pass
   3 t, all on all-day or outside-open groups with n 700–1,400, and all show **fewer** both-side breaks than the
   walk by 2–4 points (ES open above VA 24% vs 26%, GC IB above VA on outside opens 27% vs 31%). Small, but
   consistent in sign.

**Bottom line:** opening inside the prior IB is a 50/50 day for which IB extreme comes first and which side breaks
first. The useful descriptive numbers are the location ones (which prior IB edge gets traded, by open half) and
the width ones (narrow IB → both sides ~40%, wide → ~10%), and those come from distance, not direction.
