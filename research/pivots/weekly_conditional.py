"""Weekly floor and Camarilla touch rates, split by what is known after the week's first (Monday) session.

    python3 research/pivots/weekly_conditional.py

Descriptive only. The weekly counterpart of conditional.py: there the day is split into the overnight (known at
09:30) and RTH (what is counted); here the week is split into its Monday session (Sunday 18:00 - Monday 17:00, known
at the Tuesday session's open, Monday 18:00) and the rest of the week (Tuesday - Friday, what is counted).
Weeks, levels and roll handling as in core.py (levels from the prior week; roll weeks, the week after them and
short weeks dropped); weeks without a Monday session are dropped too.

    touched Tue-Fri   the high from Monday 18:00 to Friday 17:00 is at or above the level and the low at or below it

Conditions (one table each, all years and 2023+):
    1 mon_touch   was the level touched in the Monday session?
    2 mon_dir     Monday-session move (Tuesday open - week open) in prior-week ranges:
                  < -0.10 / -0.10-0 / 0-0.10 / > 0.10
    3 vs_month    Tuesday open vs the prior calendar month's high / low: above, upper half, lower half, below
                  (weeks with a roll between the prior month's start and the Tuesday open are dropped)
    4 open_zone   Tuesday open between which two weekly levels of the same type
    5 vs_week     Tuesday open vs the prior week's high / low (the week the levels come from)

Writes results/wcond_<condition>.csv and results/wcond_summary.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.conditional import half_zone, zone_names  # noqa: E402
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
MOVE = 0.10
MON_DIR = ["down > 0.10 rng", "down < 0.10 rng", "up < 0.10 rng", "up > 0.10 rng"]
SHOW = {"floor": ["S3", "S2", "S1", "PP", "R1", "R2", "R3"],
        "camarilla": ["L5", "L4", "L3", "L2", "L1", "C", "H1", "H2", "H3", "H4", "H5"]}
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def week_table(m):
    t = m.periods("week")
    rows = []
    for s, e in zip(t.start.to_numpy(), t.end.to_numpy()):
        k = s + np.searchsorted(m.bar_wd[s:e], 1)           # first bar of the Tuesday session
        if k == s or k >= e or m.bar_wd[s] != 0:
            rows.append((np.nan,) * 7)
            continue
        rows.append((m.h[s:k].max(), m.l[s:k].min(), m.o[k], m.h[k:e].max(), m.l[k:e].min(), m.c[e - 1], k))
    t[["monH", "monL", "tueO", "restH", "restL", "restC", "tk"]] = np.array(rows)
    t = t.dropna(subset=["tueO"]).copy()

    # prior calendar month's high / low from the day table, and whether a roll sits between its start and Tuesday
    day = m.day
    mon = day.index.to_period("M")
    mt = day.groupby(mon).agg(H=("H", "max"), L=("L", "min"))
    first = pd.Series(day.index, index=day.index).groupby(mon).min()
    tue = t.index + pd.Timedelta(days=1)
    pm = tue.to_period("M") - 1
    t["pmH"] = mt.H.reindex(pm).to_numpy()
    t["pmL"] = mt.L.reindex(pm).to_numpy()
    start = first.reindex(pm).to_numpy()
    rolls = np.sort(m.rolls.to_numpy())
    a = np.searchsorted(rolls, np.where(pd.isna(start), np.datetime64("NaT", "ns"), start))
    b = np.searchsorted(rolls, tue.to_numpy(), side="right")
    t["month_ok"] = ~pd.isna(start) & (a == b) & t.pmH.notna().to_numpy()
    return t


def rates(sel, touched):
    return touched[sel].mean(axis=0) if sel.any() else np.full(touched.shape[1], np.nan)


def main():
    tabs = {k: [] for k in ("mon_touch", "mon_dir", "vs_month", "open_zone", "vs_week")}
    for sym in SYMBOLS:
        m = Market(sym)
        t = week_table(m)
        x = t.tueO.to_numpy()
        move = (t.tueO - t.O).to_numpy() / t.pR.to_numpy()
        lab = {"mon_dir": np.select([move < -MOVE, move < 0, move <= MOVE], MON_DIR[:3], MON_DIR[3]),
               "vs_month": np.where(t.month_ok, half_zone(x, t.pmH.to_numpy(), t.pmL.to_numpy()), ""),
               "vs_week": half_zone(x, t.pH.to_numpy(), t.pL.to_numpy())}
        for typ, (names, fn) in TYPES.items():
            lv = fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())
            rest = (t.restH.to_numpy()[:, None] >= lv) & (t.restL.to_numpy()[:, None] <= lv)
            mon = (t.monH.to_numpy()[:, None] >= lv) & (t.monL.to_numpy()[:, None] <= lv)
            whole = mon | rest
            lab["open_zone"] = np.array(zone_names(names))[(lv < x[:, None]).sum(axis=1)]
            for per in ("all", "2023+"):
                mk = np.ones(len(t), bool) if per == "all" else (t.index >= RECENT)
                base = dict(symbol=sym, type=typ, years=per)
                for j, nm in enumerate(names):
                    tabs["mon_touch"].append(dict(**base, level=nm, weeks=int(mk.sum()),
                                                  touched_mon=mon[mk, j].mean(),
                                                  rest_if_mon=rates(mk & mon[:, j], rest[:, [j]])[0],
                                                  rest_if_not_mon=rates(mk & ~mon[:, j], rest[:, [j]])[0],
                                                  rest_all=rest[mk, j].mean(), week_all=whole[mk, j].mean()))
                for key in ("mon_dir", "vs_month", "open_zone", "vs_week"):
                    v = lab[key]
                    m2 = mk & (v != "")
                    for val in pd.unique(v[m2]):
                        sel = m2 & (v == val)
                        r = dict(**base, value=val, weeks=int(sel.sum()), share=sel.sum() / m2.sum())
                        r.update(zip(names, rates(sel, rest)))
                        r["rest_close_up"] = (t.restC.to_numpy()[sel] > x[sel]).mean()
                        tabs[key].append(r)
    for k, rows in tabs.items():
        pd.DataFrame(rows).to_csv(RESULTS / f"wcond_{k}.csv", index=False, float_format="%.4f")
    report(tabs)
    (RESULTS / "wcond_summary.txt").write_text("\n".join(OUT) + "\n")


ORDER = {"mon_dir": MON_DIR[::-1], "vs_month": ["above high", "upper half", "lower half", "below low"],
         "vs_week": ["above high", "upper half", "lower half", "below low"]}
TITLE = {"mon_dir": "2. Monday-session move (in prior-week ranges)",
         "vs_month": "3. Tuesday open vs prior month's high / low",
         "open_zone": "4. Tuesday open between which weekly levels (zones with >= 2% of weeks)",
         "vs_week": "5. Tuesday open vs prior week's high / low"}


def report(tabs):
    pd.set_option("display.width", 250)
    f = lambda d: (100 * d).round(1)
    o = pd.DataFrame(tabs["mon_touch"])
    for typ in TYPES:
        say(f"\n=== 1. weekly {typ}: % touched Monday; % touched Tue-Fri if touched Monday / if not / all; "
            "% touched in the whole week (all years)")
        q = o[(o.type == typ) & (o.years == "all") & o.level.isin(SHOW[typ])]
        cols = ["touched_mon", "rest_if_mon", "rest_if_not_mon", "rest_all", "week_all"]
        p = q.pivot(index="level", columns="symbol", values=cols)
        say(f(p.reindex(SHOW[typ][::-1]).reindex(columns=pd.MultiIndex.from_product([cols, SYMBOLS]))).to_string())
    for key in ("mon_dir", "vs_month", "open_zone", "vs_week"):
        d = pd.DataFrame(tabs[key])
        for typ in TYPES:
            for sym in SYMBOLS:
                q = d[(d.type == typ) & (d.years == "all") & (d.symbol == sym)].set_index("value")
                if key == "open_zone":
                    zn = zone_names(TYPES[typ][0])
                    keep = q.index[q.share >= 0.02]
                    q = q.reindex([z for z in zn[::-1] if z in keep])
                else:
                    q = q.reindex(ORDER[key])
                cols = ["weeks", "share"] + SHOW[typ][::-1] + ["rest_close_up"]
                s = q[cols].copy()
                s[cols[1:]] = f(s[cols[1:]])
                say(f"\n=== {TITLE[key]} | weekly {typ} | {sym.upper()} | % touched Tue-Fri (all years)")
                say(s.to_string())


if __name__ == "__main__":
    main()
