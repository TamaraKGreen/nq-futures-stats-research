"""RTH (09:30-16:00 ET) paths around the daily floor and Camarilla levels, by the conditions of conditional.py.

    python3 research/pivots/rth_paths.py

Descriptive only. Days, levels and conditions exactly as in conditional.py (daily levels from the prior futures day;
conditions known at the 09:30 open: level touched overnight, overnight move, RTH open vs prior week / prior day high
and low, RTH opening zone).

A. Furthest level reached in RTH
    Above the RTH open: the furthest level the RTH high reached; below it: the furthest level the RTH low reached.
    A level "was the furthest" on a day if RTH touched it and did not touch the next level out (away from the open).
    Each day has at most one furthest level on each side, and "none" on a side where RTH reached no level.
    rth_furthest.csv  symbol, type, years, condition, value, days, per level: % of days it was the furthest
                      (columns <level>), and % of RTH touches of it where it was the furthest (<level>_if_touched);
                      none_up / none_dn = % of days RTH reached no level above / below the open.
                      For condition on_touch the value is the level's own overnight touch (yes / no) and only that
                      level's columns are filled.

B. After the first RTH touch of a level (rest of RTH, to 16:00)
    out / back       the next level away from / toward the RTH open (for PP above the open: R1 / S1)
    reached_out      price reached the next level out at any time from the touch bar on
    reached_back     price reached the next level back at any time after the touch bar
    out_first        next level out reached before next level back (a touch bar that already reaches it counts)
    back_first       next level back reached first;  neither = neither by 16:00;  same-bar ties count as neither
    close_beyond     RTH close on the far side of the level from the open
    through / back   largest move beyond the level (from the touch bar on) / back from it (after the touch bar),
                     in prior-day ranges; median and 75th percentile
    levels_beyond    how many more levels out were touched after the touch (0 = the level was the furthest)
    touch_session    09:30-10:30 / 10:30-12:00 / 12:00-14:00 / 14:00-16:00 (an extra split for this part only)
    rth_after.csv    symbol, type, years, condition, value, level, touches, the measures above
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.conditional import ON_DIR, day_table, labels, zone_names  # noqa: E402
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market, first_after, first_touch  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
SESS = [(0, 60, "09:30-10:30"), (60, 150, "10:30-12:00"), (150, 270, "12:00-14:00"), (270, 390, "14:00-16:00")]
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def day_paths(m, t, lv):
    """Per day: furthest-level flags (days x levels) and one row per first RTH touch."""
    nL = lv.shape[1]
    furthest = np.zeros(lv.shape, bool)
    first = np.full(lv.shape, -1)
    touched = np.zeros(lv.shape, bool)
    ev = []
    for i, (k, r) in enumerate(zip(t.rk.to_numpy().astype(int), t.rr.to_numpy().astype(int))):
        h, l, c = m.h[k:r], m.l[k:r], m.c[r - 1]
        o = m.o[k]
        p = lv[i]
        above = p > o
        tt = first_touch(h, l, o, p)
        tch = tt >= 0
        touched[i] = tch
        first[i] = tt
        # furthest: touched, and the next level out (if any) not touched
        nxt_up = np.r_[tch[1:], False]
        nxt_dn = np.r_[False, tch[:-1]]
        furthest[i] = tch & np.where(above, ~nxt_up, ~nxt_dn)
        js = np.flatnonzero(tch)
        if not len(js):
            continue
        n = len(h)
        smax = np.maximum.accumulate(h[::-1])[::-1]
        smin = np.minimum.accumulate(l[::-1])[::-1]
        smax1 = np.r_[smax[1:], -np.inf]
        smin1 = np.r_[smin[1:], np.inf]
        tj = tt[js]
        ab = above[js]
        jo = np.where(ab, js + 1, js - 1)                    # next level out
        jb = np.where(ab, js - 1, js + 1)                    # next level back
        has_o = (jo >= 0) & (jo < nL)
        has_b = (jb >= 0) & (jb < nL)
        po = np.where(has_o, p[np.clip(jo, 0, nL - 1)], np.nan)
        pb = np.where(has_b, p[np.clip(jb, 0, nL - 1)], np.nan)
        pj = p[js]
        reach_o = np.where(ab, smax[tj] >= po, smin[tj] <= po) & has_o
        reach_b = np.where(ab, smin1[tj] <= pb, smax1[tj] >= pb) & has_b
        # race after the touch bar (the touch bar reaching the next level out counts as out first)
        up = np.where(ab, np.nan_to_num(po, nan=np.inf), np.nan_to_num(pb, nan=np.inf))
        dn = np.where(ab, np.nan_to_num(pb, nan=-np.inf), np.nan_to_num(po, nan=-np.inf))
        race = first_after(h, l, tj, up, dn)
        race_out = np.where(ab, race == 1, race == -1)
        race_back = np.where(ab, race == -1, race == 1)
        bar_out = np.where(ab, h[tj] >= po, l[tj] <= po) & has_o
        out_first = bar_out | race_out
        back_first = ~bar_out & race_back
        through = np.where(ab, smax[tj] - pj, pj - smin[tj])
        back = np.where(ab, pj - smin1[tj], smax1[tj] - pj)
        back = np.where(np.isfinite(back), np.maximum(back, 0), 0.0)
        hi_after, lo_after = smax[tj], smin[tj]
        beyond = np.where(ab[:, None], (p[None, :] > pj[:, None]) & (p[None, :] <= hi_after[:, None]),
                          (p[None, :] < pj[:, None]) & (p[None, :] >= lo_after[:, None])).sum(1)
        close_beyond = np.where(ab, c > pj, c < pj)
        for q in range(len(js)):
            ev.append((i, js[q], tj[q], ab[q], has_o[q], has_b[q], reach_o[q], reach_b[q], out_first[q],
                       back_first[q], close_beyond[q], through[q], back[q], beyond[q]))
    ev = pd.DataFrame(ev, columns=["day", "j", "bar", "above", "has_out", "has_back", "reached_out", "reached_back",
                                   "out_first", "back_first", "close_beyond", "through", "back", "levels_beyond"])
    return furthest, touched, ev, first


def agg_after(e):
    def f(g):
        hb, ho = g.has_back.astype(bool), g.has_out.astype(bool)
        both = hb & ho
        return pd.Series(dict(
            touches=len(g),
            reached_out=g.reached_out[ho].mean() if ho.any() else np.nan,
            reached_back=g.reached_back[hb].mean() if hb.any() else np.nan,
            out_first=g.out_first[both].mean() if both.any() else np.nan,
            back_first=g.back_first[both].mean() if both.any() else np.nan,
            neither=(1 - g.out_first[both] - g.back_first[both]).mean() if both.any() else np.nan,
            close_beyond=g.close_beyond.mean(),
            through_med=g.through_r.median(), through_p75=g.through_r.quantile(0.75),
            back_med=g.back_r.median(), back_p75=g.back_r.quantile(0.75),
            levels_beyond_0=(g.levels_beyond == 0).mean(), levels_beyond_1=(g.levels_beyond == 1).mean(),
            levels_beyond_2plus=(g.levels_beyond >= 2).mean()))
    return e.groupby("level", sort=False).apply(f)


def main():
    rows_f, rows_a = [], []
    for sym in SYMBOLS:
        m = Market(sym)
        t = day_table(m)
        lab = labels(t)
        x = t.rthO.to_numpy()
        pR = t.pR.to_numpy()
        for typ, (names, fn) in TYPES.items():
            lv = fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())
            on = (t.onH.to_numpy()[:, None] >= lv) & (t.onL.to_numpy()[:, None] <= lv)
            conds = dict(lab, open_zone=np.array(zone_names(names))[(lv < x[:, None]).sum(axis=1)])
            fur, tch, ev, _ = day_paths(m, t, lv)
            above_any = lv > x[:, None]
            none_up = ~(tch & above_any).any(1)
            none_dn = ~(tch & ~above_any).any(1)
            ev["level"] = np.array(names)[ev.j]
            ev["through_r"] = ev.through / pR[ev.day]
            ev["back_r"] = ev.back / pR[ev.day]
            ev["on_touch"] = np.where(on[ev.day, ev.j], "yes", "no")
            ev["touch_session"] = pd.cut(ev.bar, [s[0] - 1 for s in SESS] + [10 ** 6],
                                         labels=[s[2] for s in SESS]).astype(str)
            for key, v in conds.items():
                ev[key] = v[ev.day]
            dates = t.index
            for per in ("all", "2023+"):
                mk = np.ones(len(t), bool) if per == "all" else (dates >= RECENT)
                base = dict(symbol=sym, type=typ, years=per)
                # A: furthest, by day-level conditions
                for key, v in [("all", np.full(len(t), "all"))] + list(conds.items()):
                    m2 = mk & (v != "")
                    for val in pd.unique(v[m2]):
                        sel = m2 & (v == val)
                        r = dict(**base, condition=key, value=val, days=int(sel.sum()), share=sel.sum() / m2.sum(),
                                 none_up=none_up[sel].mean(), none_dn=none_dn[sel].mean())
                        for j, nm in enumerate(names):
                            r[nm] = fur[sel, j].mean()
                            ts = sel & tch[:, j]
                            r[nm + "_if_touched"] = fur[ts, j].mean() if ts.any() else np.nan
                        rows_f.append(r)
                # A: furthest, by the level's own overnight touch
                for val, onv in (("yes", True), ("no", False)):
                    r = dict(**base, condition="on_touch", value=val)
                    for j, nm in enumerate(names):
                        sel = mk & (on[:, j] == onv)
                        ts = sel & tch[:, j]
                        r[nm] = fur[sel, j].mean() if sel.any() else np.nan
                        r[nm + "_if_touched"] = fur[ts, j].mean() if ts.any() else np.nan
                    rows_f.append(r)
                # B: after the first RTH touch
                e = ev[mk[ev.day.to_numpy()]]
                for key in ["all", "on_touch", "touch_session"] + list(conds):
                    groups = [("all", e)] if key == "all" else [(val, g) for val, g in e[e[key] != ""].groupby(key)]
                    for val, g in groups:
                        a = agg_after(g).reset_index()
                        for _, row in a.iterrows():
                            rows_a.append(dict(**base, condition=key, value=val, **row.to_dict()))
    F, A = pd.DataFrame(rows_f), pd.DataFrame(rows_a)
    F.to_csv(RESULTS / "rth_furthest.csv", index=False, float_format="%.4f")
    A.to_csv(RESULTS / "rth_after.csv", index=False, float_format="%.4f")
    report(F, A)
    (RESULTS / "rth_paths_summary.txt").write_text("\n".join(OUT) + "\n")


SHOW = {"floor": ["S3", "S2", "S1", "PP", "R1", "R2", "R3"],
        "camarilla": ["L4", "L3", "L2", "L1", "C", "H1", "H2", "H3", "H4"]}
ORDER = {"on_dir": ON_DIR[::-1], "vs_week": ["above high", "upper half", "lower half", "below low"],
         "vs_day": ["above high", "upper half", "lower half", "below low"]}


def report(F, A):
    pd.set_option("display.width", 250)
    pct = lambda d: (100 * d).round(1)
    for typ in TYPES:
        lv = SHOW[typ][::-1]
        for sym in SYMBOLS:
            q = F[(F.symbol == sym) & (F.type == typ) & (F.years == "all")]
            say(f"\n=== A. {sym.upper()} {typ}: % of days each level was the furthest reached in RTH (all years)")
            parts = []
            for key in ["all", "on_dir", "vs_week", "open_zone", "vs_day"]:
                d = q[q.condition == key].set_index("value")
                if key == "open_zone":
                    order = [z for z in zone_names(TYPES[typ][0])[::-1] if z in d.index and d.loc[z, "share"] >= 0.02]
                else:
                    order = ORDER.get(key, ["all"])
                d = d.reindex(order)
                d.index = [f"{key}: {v}" for v in d.index]
                parts.append(d)
            d = pd.concat(parts)
            s = d[["days", "share", "none_up"] + lv + ["none_dn"]].copy()
            s.iloc[:, 1:] = pct(s.iloc[:, 1:])
            say(s.to_string())
            o = q[q.condition == "on_touch"].set_index("value")
            say("  by the level's own overnight touch (% furthest | % furthest when touched in RTH):")
            s = pd.DataFrame({f"{v} ON": [f"{pct(o.loc[v, nm])} | {pct(o.loc[v, nm + '_if_touched'])}" for nm in lv]
                              for v in ("yes", "no")}, index=lv)
            say(s.to_string())
        for sym in SYMBOLS:
            q = A[(A.symbol == sym) & (A.type == typ) & (A.years == "all") & (A.condition == "all")].set_index("level")
            cols = ["touches", "reached_out", "reached_back", "out_first", "back_first", "neither", "close_beyond",
                    "through_med", "through_p75", "back_med", "back_p75", "levels_beyond_0"]
            s = q.reindex(lv)[cols].copy()
            for c in ["reached_out", "reached_back", "out_first", "back_first", "neither", "close_beyond",
                      "levels_beyond_0"]:
                s[c] = pct(s[c])
            for c in ["through_med", "through_p75", "back_med", "back_p75"]:
                s[c] = s[c].round(3)
            say(f"\n=== B. {sym.upper()} {typ}: after the first RTH touch (all years; moves in prior-day ranges)")
            say(s.to_string())


if __name__ == "__main__":
    main()
