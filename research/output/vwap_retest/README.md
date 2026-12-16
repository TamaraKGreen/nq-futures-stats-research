# VWAP retest after the first 30 minutes (testing an edgeful claim)

**Claim** (edgeful, NQ, 249 sessions, 2025-12-11 → 2026-12-10). At 10:00 ET, note whether NQ is above or below
VWAP. NQ comes back to VWAP before the close in 95.6% of sessions (above 94.5%, below 96.7%). 205 of 249 (82%)
had retested by 11:00, 47 of them in the 10:00 minute. The post's text says "95.6% back by 11 am", but its own
image says 205 / 249 by 11:00.

Script: `research/vwap/vwap_retest.py`. Per-session results: `sessions_<sym>.csv`.

## Rules

- RTH VWAP from the 09:30 bar, typical price (H+L+C)/3 × volume, 1-minute bars labelled by start minute.
- At 10:00: close of the 09:59 bar vs VWAP through that bar.
- Retest: the first bar from 10:00 onward whose range contains VWAP (VWAP including that bar, as a chart draws it).
  Using VWAP through the previous bar instead changes nothing (93.7% either way on NQ).
- Through the RTH close (15:59 bar). GC uses COMEX hours: 08:20 open, checked at 08:50, close 13:30.

## 1. It replicates

| | sessions | 10:00 minute | by 11:00 | by close | above → close | below → close |
|---|---|---|---|---|---|---|
| edgeful (NQ, 12/2025-12/2026) | 249 | 18.9% | 82.3% | 95.6% | 94.5% | 96.7% |
| here, NQ 2025-12-11 → 2026-11-24 | 239 | 19.2% | 82.0% | 95.4% | 94.2% | 96.6% |
| NQ 2010-2026 | 4,058 | 22.4% | 79.5% | 93.7% | 91.6% | 96.1% |
| ES 2011-2026 | 3,631 | 25.5% | 82.0% | 95.3% | 93.6% | 97.2% |
| GC 2013-2026 (COMEX hours) | 3,016 | 19.0% | 89.3% | 96.7% | 97.2% | 96.1% |

NQ's yearly rate by the close stays between 91.6% (2022) and 95.5% (2020) in every year. With session VWAP
(anchored at 18:00) instead of RTH VWAP, NQ comes back 83% of the time.

## 2. But it is what you'd expect with no pull towards VWAP at all

At 10:00, RTH VWAP is an average of only 30 minutes, so price is close to it: NQ median 7.7 points, 0.26 × the
09:30-10:00 range. After that, VWAP keeps moving towards price as each minute is added. Baselines:

| NQ, by the close | retest |
|---|---|
| **actual VWAP** | **93.7%** |
| this session's first 30 min + another session's continuation, VWAP recomputed along the way | 94.5% |
| VWAP frozen at its 10:00 value | 80.9% |
| a fixed level the same distance on the other side of price ("mirror") | 84.2% |
| another session's path vs this session's frozen 10:00 VWAP | 83.1% |

ES: actual 95.3% vs 96.0% for the recomputed-VWAP baseline. GC: 96.7% vs 96.2%.

- **The recomputed-VWAP baseline** keeps this session's opening and VWAP mechanics but gives the rest of the day a
  continuation unrelated to this session's VWAP. It retests just as often, by 11:00 too (80.9% vs 79.5%). The
  above / below gap also comes from it (92.9% vs 96.2% on NQ), from the long-run upward drift.
- **The frozen 10:00 VWAP** is revisited less often than the mirror level the same distance away (80.9% vs 84.2%)
  and less often than by a random continuation (83.1%). Price is not drawn to that level.
- **By distance at 10:00,** the retest rate falls from 99% (within 0.1 × the opening range) to 89% (0.5-0.75 ×).
  At moderate distances (0.2-0.5 ×) real price retests slightly *less* often than the baseline, about 3-5 points
  by 11:00, which is the opposite of a magnet.

| NQ, distance at 10:00 (× 09:30-10:00 range) | n | actual by 11:00 / close | baseline by 11:00 / close |
|---|---|---|---|
| < 0.1 | 762 | 96.6 / 99.1 | 95.8 / 98.3 |
| 0.1-0.2 | 767 | 90.1 / 96.6 | 87.4 / 96.9 |
| 0.2-0.3 | 869 | 77.1 / 93.9 | 82.3 / 95.6 |
| 0.3-0.5 | 1,430 | 69.2 / 90.0 | 72.4 / 91.4 |
| 0.5-0.75 | 230 | 60.4 / 88.7 | 58.3 / 88.3 |

**Typical path:** the median retest comes 8 minutes after 10:00. Before it, NQ moves a median 13.7 points
further from VWAP (75th percentile 42 points); ES 4.1 (10); GC 2.1 (4.7).

## Verdict

The numbers are right, and they hold over 15 years and on ES and gold. But a ~95% retest rate is built into the
rule: price starts close to a 30-minute VWAP, and VWAP moves towards price all day. A continuation with no link
to VWAP retests it just as often. It says nothing about VWAP attracting price. The useful descriptive facts are
the distance table and the excursion before the retest, not the headline rate.
