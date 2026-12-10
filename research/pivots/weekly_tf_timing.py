"""Weekly levels, Tuesday - Friday: when the furthest level is first reached, by the conditions of
weekly_conditional.py.

    python3 research/pivots/weekly_tf_timing.py

Descriptive only; the weekly counterpart of rth_timing.py. Same split as weekly_conditional.py / weekly_paths.py:
the Monday session (Sunday 18:00 - Monday 17:00) is known at the Tuesday open (Monday 18:00); Tuesday to Friday
17:00 is what is counted. The furthest level on each side of the Tuesday open is the last level touched Tue-Fri
before stopping short of the next one out; its time is that of its first Tue-Fri touch. For reference, level
"Tue-Fri extreme" is the time of the Tue-Fri high (side up) / low (side down).

    weekly_tf_time.csv  symbol, type, years, side (up / down / both), level, condition, value, n, share of first
                        touches per session (Tue ... Fri) and per time of day, cumulative by Tue / Wed / Thu close,
                        median (calendar day and time; 'Tue 22:00' is in the Wednesday session)
    Conditions: all, mon_touch (the furthest level was already touched on Monday), mon_dir, vs_month, vs_week,
    open_zone - as weekly_conditional.py.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.conditional import half_zone, zone_names  # noqa: E402
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market  # noqa: E402
from research.pivots.rth_paths import day_paths  # noqa: E402
from research.pivots.weekly_conditional import MON_DIR, MOVE, week_table  # noqa: E402
from research.pivots.weekly_timing import SESS, WD, summarise  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def events(sym):
    m = Market(sym)
    t = week_table(m)
    t["rk"], t["rr"] = t.tk, t.end
    tk, te = t.tk.to_numpy().astype(int), t.end.to_numpy().astype(int)
    wmin = m.bar_wd.astype(np.int32) * 1440 + m.bar_el
    x = t.tueO.to_numpy()
    move = (t.tueO - t.O).to_numpy() / t.pR.to_numpy()
    lab = {"mon_dir": np.select([move < -MOVE, move < 0, move <= MOVE], MON_DIR[:3], MON_DIR[3]),
           "vs_month": np.where(t.month_ok, half_zone(x, t.pmH.to_numpy(), t.pmL.to_numpy()), ""),
           "vs_week": half_zone(x, t.pH.to_numpy(), t.pL.to_numpy())}
    hb = np.array([a + np.argmax(m.h[a:b]) for a, b in zip(tk, te)])
    lb = np.array([a + np.argmin(m.l[a:b]) for a, b in zip(tk, te)])
    rows = []
    for typ, (names, fn) in TYPES.items():
        lv = fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())
        mon = (t.monH.to_numpy()[:, None] >= lv) & (t.monL.to_numpy()[:, None] <= lv)
        conds = dict(lab, open_zone=np.array(zone_names(names))[(lv < x[:, None]).sum(axis=1)])
        fur, tch, ev, first = day_paths(m, t, lv)
        above = lv > x[:, None]
        for side, sel, xb in (("up", above, hb), ("down", ~above, lb)):
            ii, jj = np.nonzero(fur & sel)
            d = pd.DataFrame({"week": ii, "level": np.array(names)[jj], "wm": wmin[tk[ii] + first[ii, jj]],
                              "mon_touch": np.where(mon[ii, jj], "yes", "no")})
            e = pd.DataFrame({"week": np.arange(len(t)), "level": "Tue-Fri extreme", "wm": wmin[xb],
                              "mon_touch": ""})
            for f in (d, e):
                f["type"], f["side"] = typ, side
                rows.append(f.join(pd.DataFrame(conds), on="week"))
    ev = pd.concat(rows, ignore_index=True)
    ev["date"] = t.index[ev.week]
    ev["symbol"] = sym
    return ev


def main():
    ev = pd.concat([events(s) for s in SYMBOLS], ignore_index=True)
    rows = []
    for per in ("all", "2023+"):
        e = ev if per == "all" else ev[ev.date >= RECENT]
        for (sym, typ), g in e.groupby(["symbol", "type"]):
            for side in ("up", "down", "both"):
                gs = g if side == "both" else g[g.side == side]
                for level in ["any level", "Tue-Fri extreme"] + [v for v in gs.level.unique() if v != "Tue-Fri extreme"]:
                    if level == "Tue-Fri extreme" and side == "both":
                        continue
                    gl = gs[gs.level != "Tue-Fri extreme"] if level == "any level" else gs[gs.level == level]
                    for key in ["all", "mon_touch", "mon_dir", "vs_month", "vs_week", "open_zone"]:
                        if key == "mon_touch" and level == "Tue-Fri extreme":
                            continue
                        groups = [("all", gl)] if key == "all" else list(gl[gl[key] != ""].groupby(key))
                        for val, gg in groups:
                            rows.append(dict(symbol=sym, type=typ, years=per, side=side, level=level, condition=key,
                                             value=val, **summarise(gg.wm.to_numpy())))
    T = pd.DataFrame(rows).drop(columns=["Mon", "by_Mon_close"])
    T.to_csv(RESULTS / "weekly_tf_time.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    cols = ["n", "median"] + WD[1:] + [n for n, _, _ in SESS] + ["by_Tue_close", "by_Wed_close", "by_Thu_close"]
    for typ in TYPES:
        for sym in SYMBOLS:
            q = T[(T.symbol == sym) & (T.type == typ) & (T.years == "all") & (T.condition == "all")]
            s = q.set_index(["side", "level"])[cols].copy()
            s = s[s.n >= 20]
            s[cols[2:]] = (100 * s[cols[2:]]).round(1)
            say(f"\n=== {sym.upper()} weekly {typ}: first Tue-Fri touch of the furthest Tue-Fri level (all years)")
            say(s.to_string())
    (RESULTS / "weekly_tf_time_summary.txt").write_text("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
