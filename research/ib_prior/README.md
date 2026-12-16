# Prior range: where a range opens against the one before it, and what it does

Descriptive statistics only: % of ranges, median minutes, median distances. For each range, compared with the prior
range: where it opened (above, upper half, lower half, below), which prior extreme it traded through first, whether it
took both or neither, whether its own high or low formed first, how it ended up against the prior range (higher,
lower, inside, outside), and where it closed. Opening-hour ranges (IBs) also get what happened after them: first break,
both sides, how far back in after the first break, how far it ran, where the session closed.
NQ 2010, ES 2011 and GC 2013 onwards, all to 9 Dec 2026, 1-minute data.

Explorer page: `explorer/index.html` (also a claude.ai artifact). Every cell: `results/cells.csv.gz`; readable headline
tables: `results/report.txt`.

Run: `python3 research/ib_prior/build.py`, `python3 research/ib_prior/summarise.py`,
`python3 research/ib_prior/export_page.py`. The per-range rows (`research/output/ib_prior/rows_<sym>.parquet`)
contain prices and are git-ignored.

## Ranges

| Type | Range (New York time) | Compared with |
|---|---|---|
| RTH IB | first RTH hour (NQ / ES 09:30-10:30, GC 08:20-09:20) | yesterday's RTH IB |
| London IB | 02:00-03:00 | yesterday's |
| Asia IB | 18:00-19:00 | yesterday's |
| Asia / London / RTH | 18:00-02:00 / 02:00-08:00 / RTH (GC 08:20-13:30) | the same session yesterday |
| Full day | 18:00-17:00 | yesterday |
| RTH vs overnight | RTH | today's 18:00 to the RTH open |
| London vs Asia | London | tonight's Asia |
| 4h | six bars from 18:00 (18, 22, 02, 06, 10, 14:00-17:00) | the bar before it |
| 1h / 30m | 23 / 46 bars from 18:00 (hourly bars on the hour; 30m includes 09:30-10:00) | the bar before it; the first bar of the day vs yesterday's last (16:00 / 16:30) |

Filters (each split in `cells.csv` and the explorer): open vs prior range; range vs prior (higher / lower / inside /
outside / above or below with no overlap); range and open vs the prior value area (70% volume; the IBs use the prior
full session's); ATR regime (14-day range % ranked over 250 days, thirds); prior VIX close; width vs the median of the
last 20; own high or low formed first; prior side taken first; close vs prior; first IB break. Each also within the
groups all / open inside / upper half / lower half / above / below.

Clean data only: roll days, the day after, partial sessions and pairs across a contract roll are left out.

## Findings

1. **The half of the prior range it opens in decides which prior extreme goes first.** Opening in the upper half,
   the prior high is traded first; in the lower half, the prior low. Upper half / lower half, NQ:
   RTH IB 64% / 66%, RTH 64 / 63, full day 74 / 65, London vs Asia 71 / 66, RTH vs overnight 73 / 72,
   4h bars from 02:00 to 10:00 69-75%. ES is the same within a few points; gold is weaker on RTH (56-58%).
   The other prior side goes first usually 10-25% of the time; the rest take neither.
2. **Whether anything gets taken depends on the time of day.** Opening inside the prior range: the 4h bars at
   02:00, 06:00 and 10:00 take neither prior extreme only 4-6% of the time (NQ / ES), and take both 19-30%. The quiet
   4h bars (18:00, 22:00, 14:00) take neither 26-43% and both 2-4%. RTH inside the overnight range: neither 4%,
   both 26% (NQ); gold 17% / 11%. IBs: neither 18-40%, both 5-10%.
3. **Opening outside: how often it trades back in.** Above or below yesterday's RTH: back inside 64-66% (NQ / ES),
   gold 52-53%. RTH IB: 26-38%. Full day: 82-91%. London and Asia: 21-35%. London / Asia IB: 6-14%. Contiguous ranges
   (4h bars after the first, London vs Asia, RTH vs overnight) almost always open inside, since they start where the
   prior one ended.
4. **Own high or low first is close to even** on inside opens: 43-54% high first across all range types (median 48%). It is the relation to the
   prior range that sorts it: on inside-open RTH IB days, a higher IB formed its low first 72-80% of the time, a
   lower IB its high first 75-77%; an IB above the prior value area its low first 72-88%, below it its high first
   71-80%.
5. **The IB extreme formed last tends to break first.** NQ inside-open RTH IB days: high formed first → the IB low
   breaks first 61%; low formed first → the IB high breaks first 70%. ES 63% / 69%, gold 63% / 63%. Higher IB →
   up first 56-66%, lower IB → down first 54-57%. IB above the prior value area → up first 53-73%.
6. **After the first IB break.** RTH IB, inside opens: price comes back to the IB midpoint after 46-53% of up breaks
   and 53-60% of down breaks, and runs a median 0.5-0.8 IB widths past the break side. Narrow IBs (<0.75× normal)
   break both sides 38-43% and come back to the midpoint 63-74%; wide IBs (≥1.25×) 8-17% and 29-44%, with no break
   on 4-17% of days. London and Asia IBs break both sides 38-55% of the time and run about 1 IB width.
7. **Volatility regime moves things only a little.** Across ATR thirds and VIX bands, which prior side is taken first
   stays within about 10 points of the unfiltered rate (cells of 100+; a handful reach 12-13), and "both sides" within 7.

8. **1h and 30m bars follow the same pattern.** About 99% open inside the prior bar (they start where it ended),
   so the upper / lower half split is the one that matters. Upper half → prior high first, lower half → prior low
   first, median 61-66% across slots for all three symbols, best slots 70-73%. Own high first stays 44-53%. What
   changes by hour is whether anything gets taken: NQ hourly, the 09:00 bar takes neither prior extreme 2% of the
   time and both 41%; 03:00 neither 6%, both 24%; the 16:00, 18:00 and 19:00 bars neither 30-41%, both 3-7%; the
   11:00-12:00 lunch bars neither 21-22%, both 3-4%.

Small cells (under 30 ranges) are shown grey in the explorer; many filter × group cells are small, so read them as
rough.
