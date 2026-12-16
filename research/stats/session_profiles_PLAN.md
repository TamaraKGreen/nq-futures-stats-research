# Session profile study: plan

**Goal:** describe each of the four sessions (Asia, London, NY AM, NY PM) with a small set of profiles, then measure
how the sessions relate to one another: profile to profile, size to size, direction to direction, and each
session's prices against the earlier sessions' levels. Keep only what beats chance and holds out of sample.

Status: decisions in section 8 settled; phases 1-2 done (`research/output/session_profiles_phase1_nq.txt`, `session_profiles_phase2_nq.txt`); shapes, sequences and the size forecast added (`session_patterns.py`, `session_sequences.py`, `session_size_forecast.py`). **OOT window looked at once (2026-12-03)** for every stat that had survived dev + holdout: `research/output/session_oot_check.txt` (`session_oot_check.py`). Phase 3 done on dev + holdout only (`session_profiles_p3.py` -> `session_profiles_phase3_{nq,es,gc}.txt`; ES and gold also run through phase 2, the size forecast and the relative-size study, files suffixed `_es` / `_gc`). No untouched window is left for anything new. **Phase 4 done:** `session_profiles_p4.py` applies the six rules of section 5 to every candidate -> `research/output/session_profiles_SUMMARY.md` (final list) and `session_profiles_phase4_rows.csv`. Only phase 5 (Pine, optional) is left.

---

## 1. Scope and data

| | |
|---|---|
| Sessions (New York time) | **Asia 19:00–02:00 · London 02:00–08:00 · NY AM 08:00–12:00 · NY PM 12:00–17:00** (as in the Pine `Session Statistical Levels`) |
| Not in any session | 17:00–19:00 (the CME break and the 18:00 reopen hour) |
| Chain | ... NY PM → Asia → London → NY AM → NY PM → Asia ...; Friday NY PM → Sunday Asia counts as back to back, tagged `weekend` |
| Main symbol | NQ, 1-minute, 2010-06 → 2026-11 (`load_15y("nq")`) |
| Cross-checks | ES and gold, on the main results only |
| Minimum coverage | a session needs ≥ 40% of its minutes to have a bar, otherwise it is dropped |

**Periods (fixed now, before any results):**

| Period | Dates | Use |
|---|---|---|
| Dev | 2010-06 → 2022-12 | build and choose everything |
| Holdout | 2023-01 → 2025-07-09 | confirm; matches the cut-off of the earlier vol studies |
| OOT | 2025-07-10 → 2026-11 | the repo's out-of-time window; look **once**, at the end |

## 2. The session table (one row per session)

| Field | Definition |
|---|---|
| `o h l c`, `mid` | session prices; mid = (h + l) / 2 |
| `rng_pts`, `rng_pct`, `rng_atr` | range in points, in % of the open, and in ATR14 of the futures day, using only days finished before the session starts |
| `size` | small / normal / big = bottom / middle / top third of the same session's last 250 values of `rng_atr` |
| `er` | efficiency \|c − o\| / range |
| `clv` | close location (c − l) / range, from 0 to 1 |
| `olv` | open location, (o − l) / range |
| `t_high`, `t_low` | when the high and the low were made, as a fraction of the session (0–1) |
| `first` | whether the high or the low came first |
| `gap` | open minus the previous session's close, in ATR |
| `open_vs_prev` | where the open sits against the previous session: above high, upper half, lower half, below low |
| `vs_prev` | took the previous session's high only, low only, both (outside), or neither (inside) |
| `vol`, `vol_rel` | volume, and volume against the same session's 20-day median |

Saved as a parquet cache and rebuilt by the script, not committed (as with the other large intermediate files).

## 3. Profiles (fixed definitions, decided before looking)

Each session gets one **shape** and one **size** tag. They are kept separate so the transition tables keep enough
data per cell. Shapes are assigned in the order below; the first rule that matches wins.

| # | Shape | Rule |
|---|---|---|
| 1 | **Trend up / down** | `er ≥ 0.60`, direction from c − o |
| 2 | **Inside** | high ≤ previous session's high and low ≥ previous session's low |
| 3 | **Expansion** | took both the previous session's high and its low (an outside session) without trending |
| 4 | **Rejection up** | `clv ≥ 0.75` and `olv ≥ 0.50`: opened high, sold off, closed near the high (a long lower wick) |
| 4 | **Rejection down** | mirror image: `clv ≤ 0.25` and `olv ≤ 0.50` |
| 5 | **Rotation** | everything else: closes back in the body of its range |

Trend comes first, so a session that trends is a trend whatever it did to the previous session's range. Inside and
expansion are measured against the previous session, so their base rates depend on the link (a small session after
a big one is often inside). Every comparison is therefore made against the same link's own base rate, never across
links.

Sizes: small, normal or big (section 2). Shape × size gives up to 21 combined labels. Those are used only where a cell
has at least 100 cases.

Robustness on the definitions: trend cut-off at 0.5 and 0.7, wick cut-off at 0.67 and 0.80, and the order of rules 1–3
swapped (inside and expansion before trend). A result has to hold across these, not at one setting only.

## 4. Analyses

### 4.1 Profile frequencies
- How often each shape and size occurs in each session, by year and by regime (VIX/VIX3M, as in the vol study).
- Checks: are the shares stable over time, and does any session have a distinctive profile (e.g. NY PM rejections)?

### 4.2 Transitions: one step
Four links: Asia → London, London → NY AM, NY AM → NY PM, NY PM → next Asia.
- P(next shape | previous shape), P(next size | previous size), and P(next shape | previous shape × size).
- For every cell: the gain over the next session's own base rate, with a 95% block-bootstrap interval (blocks of 20 days).
- An overall measure of dependence per link (Cramér's V, compared against shuffled data).
- Same direction vs opposite direction for trend → trend and rejection → trend.

### 4.3 Transitions: two steps and the whole day
- P(next | previous two), as in the rotation study, generalised to all the shapes.
- **Day paths:** the four-session sequence of shapes from Asia to NY PM. The most common paths, and observed against
  expected if sessions were unrelated (each session's labels shuffled across days).
- Grouped versions for readable output, e.g. "overnight trend, NY rotates" or "everything rotates".

### 4.4 Levels between sessions
For each session against the previous one, and against **every earlier session of the same futures day**:
- Took the high only, the low only, both, or neither; which was taken first; and when (fraction of the session).
- After taking a level: closed back inside (sweep) or held beyond (break). How far it ran beyond the level, in ATR.
- Touched the previous session's mid, open and close.
- Combined patterns, e.g. London took the Asia high → does NY AM take the London high, the London low, or the Asia low?
- **Random-walk benchmark for every touch rate.** A level close to the open gets hit just because it is close (the
  repo already found this for IB and unreached levels). Each rate is compared with a random walk that has the same
  volatility and the same starting distance. Only the excess over that benchmark counts.

### 4.5 Where the day's high and low are made
- Which session holds the futures day's high and low, and both together (4 × 4 table).
- Updated as the day runs. At 02:00, 08:00 and 12:00, given what is known: P(a later session makes a new day high or
  low), conditioned on the profiles so far and on where price sits in the day's range.

### 4.6 Size and direction links
- Correlation of `rng_atr` between every pair of sessions, and the same after removing each session's 20-day level,
  to separate same-day clustering from regime.
- Direction agreement between each pair of sessions against 50%. The earlier work found direction effects of only
  3–6 points, so this is mainly a check.

### 4.7 At the decision points
Information known at 02:00, 08:00 and 12:00, used to predict the next session's shape, size, direction and level
interactions. The search runs in dev only. Candidates are written to a list, and only that list is checked in the
holdout.

## 5. Rules for "this is real"

A stat makes the final list only if **all** of these hold:
1. At least 100 cases in dev and at least 40 in the holdout.
2. At least 5 points away from the base rate in dev, and the same sign in the holdout.
3. The 95% interval in dev excludes zero.
4. For level-touch stats: beats the random-walk benchmark, not just the raw base rate.
5. Holds on at least one of ES or gold, or the difference is explained.
6. Holds across the robustness settings in section 3.

All tests run are counted. The summary reports how many passed out of how many were tried, so chance hits can be
judged (with roughly 1,000 tests, about 50 will look significant at 95% by luck).

The OOT window is checked once, on the final list only, and reported as it comes out.

## 6. Deliverables

| File | What |
|---|---|
| `research/stats/session_profiles.py` | builds the session table and profiles; `--part` runs one analysis at a time |
| `research/output/session_profiles_*.txt` / `.csv` | one result file per analysis (4.1–4.7) |
| `research/output/session_profiles_SUMMARY.md` | the stats that passed section 5, in plain language, with dev / holdout / OOT side by side |
| Pine (optional, last) | the surviving stats shown live, in `Session Statistical Levels` or a new table indicator |

## 7. Order of work

| Phase | Work | Check-in |
|---|---|---|
| 1 | Session table, profiles, 4.1 frequencies, sanity checks (coverage, DST, rolls, weekends) | review the profile shares before going on |
| 2 | 4.2 one-step transitions, 4.4 levels with the random-walk benchmark | first look at what links exist |
| 3 | 4.3 two-step transitions and day paths, 4.5 day high / low, 4.6 size and direction | |
| 4 | 4.7 decision-point candidates, holdout check, OOT once, summary | final list |
| 5 | Pine indicator, if wanted | |

## 8. Decisions (settled)

1. **Shapes:** trend, inside, expansion, rejection, rotation (section 3).
2. **Sessions:** the four above. A 2-hour Globex open session (18:00–20:00) was tried and dropped.
3. **Periods:** dev to 2022, holdout 2023 → 2025-07-09, OOT after that.
4. **Event days:** not part of this study.
