"""Weekly floor and Camarilla levels: which is the furthest reached in the week, and when it is first reached.

    python3 research/pivots/weekly_timing.py

Descriptive only. Week = Sunday 18:00 - Friday 17:00 ET, levels from the prior week (core.py; roll weeks, the week
after them and short weeks dropped). Whole futures week, overnight included (weekly levels are not RTH levels).
On each side of the week's open (Sunday 18:00), the furthest level is the last level the week touched before stopping
short of the next one out. Its time is that of its first touch. The time of the week's high (side up) and low (side
down) is given for reference as level "week extreme".

Time of week: the session's weekday (Mon = the session Sunday 18:00 - Monday 17:00, ... Fri) and the time of day;
medians are given as calendar day and clock time (so 'Tue 22:00' is in the Wednesday session):
    18-03 Asia, 03-08 London, 08-09:30, 09:30-12, 12-16, 16-17

Conditions known at the week's open (analogues of the daily RTH study):
    vs_week    week open vs the prior week's high / low: above high, upper half, lower half, below low
    open_zone  week open between which two weekly levels
    prev_week  the prior week's direction (close vs open): up / down
    on_touch   whether the furthest level was already touched in the Monday session (known only after Monday)

    weekly_furthest.csv       % of weeks each level was the furthest, by condition
    weekly_furthest_time.csv  symbol, type, years, side (up / down / both), level, condition, value, n,
                              share of first touches per weekday and per time of day, cumulative share by each day's
                              close (Mon ... Thu), median (weekday and time)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.conditional import half_zone, zone_names  # noqa: E402
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market, first_touch  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
WD = ["Mon", "Tue", "Wed", "Thu", "Fri"]
SESS = [("18-03 Asia", 0, 540), ("03-08 London", 540, 840), ("08-09:30", 840, 930), ("09:30-12", 930, 1080),
        ("12-16", 1080, 1320), ("16-17", 1320, 1440)]
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def week_clock(wm):
    """Minutes since the week opened (Sunday 18:00 = 0) -> calendar day and time, e.g. 'Tue 22:00' (which belongs to
    the Wednesday session)."""
    d, el = divmod(int(round(wm)), 1440)
    clock = (1080 + el) % 1440
    cal = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri"][min(d, 4) + (1 if el >= 360 else 0)]
    return f"{cal} {clock // 60:02d}:{clock % 60:02d}"


def summarise(wm):
    wm = np.asarray(wm)
    r = dict(n=len(wm))
    if not len(wm):
        return r
    d, el = wm // 1440, wm % 1440
    for i, w in enumerate(WD):
        r[w] = (d == i).mean()
    for name, a, b in SESS:
        r[name] = ((el >= a) & (el < b)).mean()
    for i, w in enumerate(WD[:4]):
        r[f"by_{w}_close"] = (wm < (i + 1) * 1440 - 60).mean()
    r["median"] = week_clock(np.median(wm))
    return r


def week_events(sym):
    m = Market(sym)
    t = m.periods("week")
    wmin = m.bar_wd.astype(np.int32) * 1440 + m.bar_el          # minutes since the week opened, per bar
    O, pH, pL = t.O.to_numpy(), t.pH.to_numpy(), t.pL.to_numpy()
    conds = {"vs_week": half_zone(O, pH, pL),
             "prev_week": np.where(t.pC.to_numpy() >= t.pO.to_numpy(), "up", "down")}
    ext_rows, rows, fur_rows = [], [], []
    hb = np.array([s + np.argmax(m.h[s:e]) for s, e in zip(t.start, t.end)])
    lb = np.array([s + np.argmin(m.l[s:e]) for s, e in zip(t.start, t.end)])
    for typ, (names, fn) in TYPES.items():
        lv = fn(pH, t.pL.to_numpy(), t.pC.to_numpy())
        zn = np.array(zone_names(names))[(lv < O[:, None]).sum(axis=1)]
        cz = dict(conds, open_zone=zn)
        fur = np.zeros(lv.shape, bool)
        first = np.full(lv.shape, -1)
        mon = np.zeros(lv.shape, bool)
        for i, (s, e) in enumerate(zip(t.start.to_numpy(), t.end.to_numpy())):
            h, l = m.h[s:e], m.l[s:e]
            p = lv[i]
            tt = first_touch(h, l, O[i], p)
            tch = tt >= 0
            above = p > O[i]
            fur[i] = tch & np.where(above, ~np.r_[tch[1:], False], ~np.r_[False, tch[:-1]])
            first[i] = np.where(tch, s + tt, -1)
            mon_end = s + np.searchsorted(m.bar_wd[s:e], 1)              # end of the Monday session
            mon[i] = tch & (first[i] < mon_end)
        above = lv > O[:, None]
        for side, sel, xb in (("up", above, hb), ("down", ~above, lb)):
            ii, jj = np.nonzero(fur & sel)
            d = pd.DataFrame({"week": ii, "level": np.array(names)[jj], "wm": wmin[first[ii, jj]],
                              "on_touch": np.where(mon[ii, jj], "yes", "no")})
            x = pd.DataFrame({"week": np.arange(len(t)), "level": "week extreme", "wm": wmin[xb], "on_touch": ""})
            for e in (d, x):
                e["type"], e["side"] = typ, side
                rows.append(e.join(pd.DataFrame(cz), on="week"))
        # % of weeks each level was the furthest
        for per in ("all", "2023+"):
            mk = np.ones(len(t), bool) if per == "all" else (t.index >= RECENT)
            for key, v in [("all", np.full(len(t), "all"))] + list(cz.items()):
                for val in pd.unique(v[mk]):
                    sl = mk & (v == val)
                    r = dict(symbol=sym, type=typ, years=per, condition=key, value=val, weeks=int(sl.sum()),
                             share=sl.sum() / mk.sum(), none_up=(~(fur & above)[sl].any(1)).mean(),
                             none_dn=(~(fur & ~above)[sl].any(1)).mean())
                    r.update({nm: fur[sl, j].mean() for j, nm in enumerate(names)})
                    fur_rows.append(r)
    ev = pd.concat(rows, ignore_index=True)
    ev["date"] = t.index[ev.week]
    ev["symbol"] = sym
    return ev, fur_rows


def main():
    evs, furs = zip(*(week_events(s) for s in SYMBOLS))
    ev = pd.concat(evs, ignore_index=True)
    F = pd.DataFrame([r for f in furs for r in f])
    F.to_csv(RESULTS / "weekly_furthest.csv", index=False, float_format="%.4f")
    rows = []
    for per in ("all", "2023+"):
        e = ev if per == "all" else ev[ev.date >= RECENT]
        for (sym, typ), g in e.groupby(["symbol", "type"]):
            for side in ("up", "down", "both"):
                gs = g if side == "both" else g[g.side == side]
                for level in ["any level", "week extreme"] + [v for v in gs.level.unique() if v != "week extreme"]:
                    if level == "week extreme" and side == "both":
                        continue
                    gl = gs[gs.level != "week extreme"] if level == "any level" else gs[gs.level == level]
                    for key in ["all", "on_touch", "vs_week", "prev_week", "open_zone"]:
                        if key == "on_touch" and level == "week extreme":
                            continue
                        groups = [("all", gl)] if key == "all" else list(gl[gl[key] != ""].groupby(key))
                        for val, gg in groups:
                            rows.append(dict(symbol=sym, type=typ, years=per, side=side, level=level, condition=key,
                                             value=val, **summarise(gg.wm.to_numpy())))
    T = pd.DataFrame(rows)
    T.to_csv(RESULTS / "weekly_furthest_time.csv", index=False, float_format="%.4f")
    # weekday x time-of-day matrix of first touches of the furthest level (either side)
    mats = []
    for (sym, typ), g in ev[ev.level != "week extreme"].groupby(["symbol", "type"]):
        d, el = g.wm // 1440, g.wm % 1440
        sess = pd.cut(el, [a for _, a, _ in SESS] + [1440], right=False, labels=[n for n, _, _ in SESS])
        mt = pd.crosstab(np.array(WD)[np.minimum(d, 4)], sess, normalize="all").reindex(WD)
        mt.insert(0, "symbol", sym)
        mt.insert(1, "type", typ)
        mats.append(mt)
    M = pd.concat(mats)
    M.index.name = "weekday"
    M.to_csv(RESULTS / "weekly_furthest_time_matrix.csv", float_format="%.4f")
    report(F, T, M)
    (RESULTS / "weekly_timing_summary.txt").write_text("\n".join(OUT) + "\n")


def report(F, T, M):
    pd.set_option("display.width", 250)
    for typ in TYPES:
        for sym in SYMBOLS:
            q = T[(T.symbol == sym) & (T.type == typ) & (T.years == "all") & (T.condition == "all")]
            cols = ["n", "median"] + WD + [n for n, _, _ in SESS] + [f"by_{w}_close" for w in WD[:4]]
            s = q.set_index(["side", "level"])[cols].copy()
            s = s[s.n >= 20]
            s[cols[2:]] = (100 * s[cols[2:]]).round(1)
            say(f"\n=== {sym.upper()} weekly {typ}: first touch of the furthest level (all years)")
            say(s.to_string())
            mt = M[(M.symbol == sym) & (M.type == typ)].drop(columns=["symbol", "type"])
            say("  weekday x time of day, % of all furthest-level first touches:")
            say((100 * mt).round(1).to_string())


if __name__ == "__main__":
    main()
