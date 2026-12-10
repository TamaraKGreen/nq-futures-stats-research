"""RTH touch rates of the daily floor and Camarilla levels, split by what is known at the 09:30 ET open.

    python3 research/pivots/conditional.py

Descriptive only. For every usable futures day (core.py: 18:00-17:00 ET, levels from the prior futures day,
roll and holiday days dropped), NQ / ES / GC:

    overnight (ON)  18:00 - 09:29 ET;  RTH  09:30 - 15:59 ET (the same window for gold)
    RTH open        open of the 09:30 bar
    touched in RTH  the RTH high is at or above the level and the RTH low at or below it
    touched ON      the same for the overnight high / low

Conditions (one table each, all years and 2023+):
    1 on_touch    was the level touched overnight?
    2 on_dir      overnight move (RTH open - 18:00 open) in prior-day ranges: < -0.25 / -0.25-0 / 0-0.25 / > 0.25
    3 vs_week     RTH open vs the prior week's high / low: above, upper half, lower half, below
                  (days whose prior week or current week-to-date contains a roll are dropped)
    4 open_zone   RTH open between which two levels of the same type
    5 vs_day      RTH open vs the prior futures day's high / low (the day the levels come from): above, upper half,
                  lower half, below

Writes results/cond_<condition>.csv (symbol, type, years, condition value, days, share of days, % touched in RTH
per level) and results/cond_summary.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
ON_END, RTH_END = 930, 1320            # minutes since 18:00: 09:30 and 16:00
SHOW = {"floor": ["S3", "S2", "S1", "PP", "R1", "R2", "R3"], "camarilla": ["L4", "L3", "L2", "L1", "C", "H1", "H2", "H3", "H4"]}
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def zone_names(names):
    return [f"<{names[0]}"] + [f"{a}-{b}" for a, b in zip(names[:-1], names[1:])] + [f">{names[-1]}"]


def half_zone(x, hi, lo):
    mid = (hi + lo) / 2
    return np.select([x > hi, x >= mid, x >= lo], ["above high", "upper half", "lower half"], "below low")


def day_table(m):
    t = m.periods("day")
    el = m.bar_el
    rows = []
    for s, e in zip(t.start.to_numpy(), t.end.to_numpy()):
        k = s + np.searchsorted(el[s:e], ON_END)
        r = s + np.searchsorted(el[s:e], RTH_END)
        if k == s or r - k < 300 or el[k] != ON_END:      # need an overnight, a 09:30 bar and a full RTH
            rows.append((np.nan,) * 9)
            continue
        rows.append((m.h[s:k].max(), m.l[s:k].min(), m.o[s], m.o[k], m.h[k:r].max(), m.l[k:r].min(), m.c[r - 1], k, r))
    t[["onH", "onL", "onO", "rthO", "rthH", "rthL", "rthC", "rk", "rr"]] = np.array(rows)
    t = t.dropna(subset=["rthO"]).copy()

    # prior week's high / low, and whether a roll sits between the prior week's start and this day
    w = m.week
    wk = (t.index - pd.to_timedelta(t.index.dayofweek, unit="D")).normalize()
    prev = w[["H", "L", "start"]].shift(1).reindex(wk)
    t["pwH"], t["pwL"] = prev.H.to_numpy(), prev.L.to_numpy()
    roll_pos = np.sort(m.day.loc[m.day.index.isin(m.rolls), "start"].to_numpy())
    pws = prev.start.to_numpy()
    a = np.searchsorted(roll_pos, np.nan_to_num(pws, nan=-1))
    b = np.searchsorted(roll_pos, t.end.to_numpy())
    t["week_ok"] = ~np.isnan(pws) & (a == b)
    return t


ON_DIR = ["bearish > 0.25 rng", "bearish < 0.25 rng", "bullish < 0.25 rng", "bullish > 0.25 rng"]


def labels(t):
    """Day-level conditions 2, 3 and 5 (condition 4, the opening zone, depends on the level type)."""
    x = t.rthO.to_numpy()
    on_move = (t.rthO - t.onO).to_numpy() / t.pR.to_numpy()
    on_dir = np.select([on_move < -0.25, on_move < 0, on_move <= 0.25], ON_DIR[:3], ON_DIR[3])
    vs_week = np.where(t.week_ok, half_zone(x, t.pwH.to_numpy(), t.pwL.to_numpy()), "")
    vs_day = half_zone(x, t.pH.to_numpy(), t.pL.to_numpy())
    return {"on_dir": on_dir, "vs_week": vs_week, "vs_day": vs_day}


def rates(sel, touched):
    return touched[sel].mean(axis=0) if sel.any() else np.full(touched.shape[1], np.nan)


def main():
    tabs = {k: [] for k in ("on_touch", "on_dir", "vs_week", "open_zone", "vs_day")}
    for sym in SYMBOLS:
        t = day_table(Market(sym))
        x = t.rthO.to_numpy()
        lab = labels(t)
        on_dir, vs_week, vs_day = lab["on_dir"], lab["vs_week"], lab["vs_day"]
        for typ, (names, fn) in TYPES.items():
            lv = fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())
            rth = (t.rthH.to_numpy()[:, None] >= lv) & (t.rthL.to_numpy()[:, None] <= lv)
            on = (t.onH.to_numpy()[:, None] >= lv) & (t.onL.to_numpy()[:, None] <= lv)
            zn = np.array(zone_names(names))[(lv < x[:, None]).sum(axis=1)]
            for per in ("all", "2023+"):
                mk = np.ones(len(t), bool) if per == "all" else (t.index >= RECENT)
                base = dict(symbol=sym, type=typ, years=per)
                n = mk.sum()
                # 1: per level, conditioned on that level's own overnight touch
                for j, nm in enumerate(names):
                    tabs["on_touch"].append(dict(**base, level=nm, days=n,
                                                 touched_on=on[mk, j].mean(),
                                                 rth_if_on=rates(mk & on[:, j], rth[:, [j]])[0],
                                                 rth_if_not_on=rates(mk & ~on[:, j], rth[:, [j]])[0],
                                                 rth_all=rth[mk, j].mean()))
                for key, lab in (("on_dir", on_dir), ("vs_week", vs_week), ("open_zone", zn), ("vs_day", vs_day)):
                    m2 = mk & (lab != "")
                    for v in pd.unique(lab[m2]):
                        sel = m2 & (lab == v)
                        r = dict(**base, value=v, days=int(sel.sum()), share=sel.sum() / m2.sum())
                        r.update(zip(names, rates(sel, rth)))
                        r["rth_close_up"] = (t.rthC.to_numpy()[sel] > x[sel]).mean()
                        tabs[key].append(r)
    for k, rows in tabs.items():
        pd.DataFrame(rows).to_csv(RESULTS / f"cond_{k}.csv", index=False, float_format="%.4f")
    report(tabs)
    (RESULTS / "cond_summary.txt").write_text("\n".join(OUT) + "\n")


ORDER = {"on_dir": ["bearish > 0.25 rng", "bearish < 0.25 rng", "bullish < 0.25 rng", "bullish > 0.25 rng"],
         "vs_week": ["above high", "upper half", "lower half", "below low"],
         "vs_day": ["above high", "upper half", "lower half", "below low"]}
TITLE = {"on_dir": "2. overnight move (18:00 open -> 09:30 open, in prior-day ranges)",
         "vs_week": "3. RTH open vs prior week's high / low",
         "open_zone": "4. RTH open between which daily levels (zones with >= 2% of days)",
         "vs_day": "5. RTH open vs prior day's high / low"}


def report(tabs):
    pd.set_option("display.width", 250)
    f = lambda d: (100 * d).round(1)
    o = pd.DataFrame(tabs["on_touch"])
    for typ in TYPES:
        say(f"\n=== 1. {typ}: % touched overnight, % touched in RTH if touched overnight / if not / all (all years)")
        q = o[(o.type == typ) & (o.years == "all") & o.level.isin(SHOW[typ])]
        p = q.pivot(index="level", columns="symbol", values=["touched_on", "rth_if_on", "rth_if_not_on", "rth_all"])
        say(f(p.reindex(SHOW[typ][::-1])[[(v, s) for v in p.columns.levels[0][[3, 1, 2, 0]] for s in SYMBOLS]]
              .reindex(columns=pd.MultiIndex.from_product([["touched_on", "rth_if_on", "rth_if_not_on", "rth_all"],
                                                           SYMBOLS]))).to_string())
    for key in ("on_dir", "vs_week", "open_zone", "vs_day"):
        d = pd.DataFrame(tabs[key])
        for typ in TYPES:
            for sym in SYMBOLS:
                q = d[(d.type == typ) & (d.years == "all") & (d.symbol == sym)].set_index("value")
                if key == "open_zone":
                    zn = zone_names(TYPES[typ][0])
                    q = q[q.share >= 0.02].reindex([z for z in zn[::-1] if z in q.index[q.share >= 0.02]])
                else:
                    q = q.reindex(ORDER[key])
                cols = ["days", "share"] + SHOW[typ][::-1] + ["rth_close_up"]
                say(f"\n=== {TITLE[key]} | {typ} | {sym.upper()} | % touched in RTH (all years)")
                s = q[cols].copy()
                s[cols[1:]] = f(s[cols[1:]])
                say(s.to_string())


if __name__ == "__main__":
    main()
