# NQ RTH scalping blueprint

Pre-registered plan: [`PLAN.md`](PLAN.md). Nothing is tuned on OOT or the 2012-19 lockbox.

## Status
- [x] Phase 0 — engine: data (dev / oot / lockbox), levels, FVG / iFVG (1m / 5m / 15m), 1m fill simulator, unit tests, chart spot-checks
- [x] Phase 1 — bias layer: [`results/phase1_summary.md`](results/phase1_summary.md)
- [x] Phase 2 — entry families: [`results/phase2_summary.md`](results/phase2_summary.md)
- [x] Phase 2b — setup × trigger grid: [`results/phase2b_summary.md`](results/phase2b_summary.md)
- [x] Phase 3 — exits
- [x] Phase 4 — meta-label filter (rejected)
- [x] Phase 5 — freeze → OOT → lockbox: **both systems fail** ([`results/phase3_5_summary.md`](results/phase3_5_summary.md))
- [ ] Phase 6 — rulebook + indicators: not built, since no system passed

## Layout
| Path | |
|---|---|
| `engine/data.py` | `load_split('dev'\|'oot'\|'lockbox')`, cost constants (5 MNQ, $6.50 RT = 0.65 pt, 1-tick slippage) |
| `engine/levels.py` | `build_levels(df)` → every key level as known at each bar's open |
| `engine/fvg.py` | `resample`, `detect` (FVGs + inversions, close or wick mode), `live_at` |
| `engine/sim.py` | `Bars`, `trade`, `run` — conservative 1m fills, 50-pt / 30-min caps |
| `bias/` | phase 1: `build_cache.py <split>` (features/labels), `run_phase1.py` (walk-forward), `b2_check.py` |
| `entries/` | phase 2: `signals.py` (E1–E4 generators), `run_phase2.py` (controls, filters, metrics); phase 2b: `setups.py`, `triggers.py`, `run_phase2b.py` |
| `system/` | phases 3–5: `core.py` (candidates C1 / C2, exits, control, vol-scaled costs), `run_phase3.py`, `run_phase4.py`, `run_phase5.py dev\|oot\|lockbox`; `results/frozen.json` holds the frozen choices |
| `tests/` | `python3 -m pytest -q research/blueprint/tests` |
| `scripts/spotcheck.py` | charts + level/iFVG tables for chosen days → `spotcheck/` (raw contract prices) |

Run from the repo root: `pip install -r requirements.txt pyarrow scikit-learn hmmlearn matplotlib`.
