"""Weekly levels, Tuesday - Friday: the furthest level reached and where price went after the first touch, by the
conditions of weekly_conditional.py.

    python3 research/pivots/weekly_paths.py

Descriptive only; the weekly counterpart of rth_paths.py. The week is split into its Monday session (Sunday 18:00 -
Monday 17:00, known at the Tuesday open, Monday 18:00) and Tuesday - Friday (what is counted, to Friday 17:00), just
as rth_paths.py splits the day into the overnight and RTH. Weeks, levels and conditions as in weekly_conditional.py.

A. Furthest level reached Tue-Fri: on each side of the Tuesday open, the last level touched before stopping short of
   the next one out ("none" if no level on that side was reached).
   weekly_tf_furthest.csv  symbol, type, years, condition, value, weeks, share, none_up / none_dn, per level % of
                           weeks it was the furthest (<level>) and % of its Tue-Fri touches (<level>_if_touched).
                           For condition mon_touch the value is the level's own Monday touch (yes / no).
B. After the first Tue-Fri touch of a level, to Friday 17:00 (definitions as rth_paths.py; moves in prior-week
   ranges, RTH close -> Friday 17:00 close). Extra split touch_day = session of the first touch (Tue ... Fri).
   weekly_tf_after.csv     symbol, type, years, condition, value, level, touches and the measures
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.conditional import half_zone, zone_names  # noqa: E402
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market  # noqa: E402
from research.pivots.rth_paths import agg_after, day_paths  # noqa: E402
from research.pivots.weekly_conditional import MON_DIR, MOVE, week_table  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
WD = ["Mon", "Tue", "Wed", "Thu", "Fri"]
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def main():
    rows_f, rows_a = [], []
    for sym in SYMBOLS:
        m = Market(sym)
        t = week_table(m)
        t["rk"], t["rr"] = t.tk, t.end                     # day_paths reads the window [rk, rr)
        x = t.tueO.to_numpy()
        pR = t.pR.to_numpy()
        move = (t.tueO - t.O).to_numpy() / pR
        lab = {"mon_dir": np.select([move < -MOVE, move < 0, move <= MOVE], MON_DIR[:3], MON_DIR[3]),
               "vs_month": np.where(t.month_ok, half_zone(x, t.pmH.to_numpy(), t.pmL.to_numpy()), ""),
               "vs_week": half_zone(x, t.pH.to_numpy(), t.pL.to_numpy())}
        for typ, (names, fn) in TYPES.items():
            lv = fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())
            mon = (t.monH.to_numpy()[:, None] >= lv) & (t.monL.to_numpy()[:, None] <= lv)
            conds = dict(lab, open_zone=np.array(zone_names(names))[(lv < x[:, None]).sum(axis=1)])
            fur, tch, ev, _ = day_paths(m, t, lv)
            above_any = lv > x[:, None]
            none_up = ~(tch & above_any).any(1)
            none_dn = ~(tch & ~above_any).any(1)
            ev["level"] = np.array(names)[ev.j]
            ev["through_r"] = ev.through / pR[ev.day]
            ev["back_r"] = ev.back / pR[ev.day]
            ev["mon_touch"] = np.where(mon[ev.day, ev.j], "yes", "no")
            ev["touch_day"] = np.array(WD)[m.bar_wd[t.tk.to_numpy().astype(int)[ev.day] + ev.bar]]
            for key, v in conds.items():
                ev[key] = v[ev.day]
            for per in ("all", "2023+"):
                mk = np.ones(len(t), bool) if per == "all" else (t.index >= RECENT)
                base = dict(symbol=sym, type=typ, years=per)
                for key, v in [("all", np.full(len(t), "all"))] + list(conds.items()):
                    m2 = mk & (v != "")
                    for val in pd.unique(v[m2]):
                        sel = m2 & (v == val)
                        r = dict(**base, condition=key, value=val, weeks=int(sel.sum()), share=sel.sum() / m2.sum(),
                                 none_up=none_up[sel].mean(), none_dn=none_dn[sel].mean())
                        for j, nm in enumerate(names):
                            r[nm] = fur[sel, j].mean()
                            ts = sel & tch[:, j]
                            r[nm + "_if_touched"] = fur[ts, j].mean() if ts.any() else np.nan
                        rows_f.append(r)
                for val, monv in (("yes", True), ("no", False)):
                    r = dict(**base, condition="mon_touch", value=val)
                    for j, nm in enumerate(names):
                        sel = mk & (mon[:, j] == monv)
                        ts = sel & tch[:, j]
                        r[nm] = fur[sel, j].mean() if sel.any() else np.nan
                        r[nm + "_n"] = int(sel.sum())
                        r[nm + "_if_touched"] = fur[ts, j].mean() if ts.any() else np.nan
                    rows_f.append(r)
                e = ev[mk[ev.day.to_numpy()]]
                for key in ["all", "mon_touch", "touch_day"] + list(conds):
                    groups = [("all", e)] if key == "all" else [(val, g) for val, g in e[e[key] != ""].groupby(key)]
                    for val, g in groups:
                        a = agg_after(g).reset_index()
                        for _, row in a.iterrows():
                            rows_a.append(dict(**base, condition=key, value=val, **row.to_dict()))
    F, A = pd.DataFrame(rows_f), pd.DataFrame(rows_a)
    F.to_csv(RESULTS / "weekly_tf_furthest.csv", index=False, float_format="%.4f")
    A.to_csv(RESULTS / "weekly_tf_after.csv", index=False, float_format="%.4f")
    report(F, A)
    (RESULTS / "weekly_tf_summary.txt").write_text("\n".join(OUT) + "\n")


SHOW = {"floor": ["S3", "S2", "S1", "PP", "R1", "R2", "R3"],
        "camarilla": ["L5", "L4", "L3", "L2", "L1", "C", "H1", "H2", "H3", "H4", "H5"]}


def report(F, A):
    pd.set_option("display.width", 250)
    pct = lambda d: (100 * d).round(1)
    for typ in TYPES:
        lv = SHOW[typ][::-1]
        for sym in SYMBOLS:
            q = F[(F.symbol == sym) & (F.type == typ) & (F.years == "all") & (F.condition != "mon_touch")]
            s = q.set_index(["condition", "value"])[["weeks", "share", "none_up"] + lv + ["none_dn"]].copy()
            s.iloc[:, 1:] = pct(s.iloc[:, 1:])
            say(f"\n=== A. {sym.upper()} weekly {typ}: % of weeks each level was the furthest reached Tue-Fri")
            say(s.to_string())
            q = A[(A.symbol == sym) & (A.type == typ) & (A.years == "all") & (A.condition == "all")].set_index("level")
            cols = ["touches", "reached_out", "reached_back", "out_first", "back_first", "neither", "close_beyond",
                    "through_med", "through_p75", "back_med", "back_p75", "levels_beyond_0"]
            s = q.reindex(lv)[cols].copy()
            for c in ["reached_out", "reached_back", "out_first", "back_first", "neither", "close_beyond",
                      "levels_beyond_0"]:
                s[c] = pct(s[c])
            say(f"\n=== B. {sym.upper()} weekly {typ}: after the first Tue-Fri touch (moves in prior-week ranges)")
            say(s.round(3).to_string())


if __name__ == "__main__":
    main()
