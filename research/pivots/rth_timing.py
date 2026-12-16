"""When in RTH the furthest level is reached - daily floor and Camarilla levels, NQ / ES / GC.

    python3 research/pivots/rth_timing.py

Descriptive only. Days, levels, conditions and "furthest level" exactly as in conditional.py / rth_paths.py:
on each side of the 09:30 open, the furthest level is the last level RTH touched before stopping short of the next
one out. Its time here is the time of its FIRST touch in RTH (the RTH high / low itself can come later, beyond
the level). For reference the time of the RTH high (side up) and RTH low (side down) is given as level "RTH extreme".

    rth_furthest_time.csv   symbol, type, years, side (up / down / both), level (a level, "any level" or
                            "RTH extreme"), condition, value, n (days), share of those touches in each half hour
                            (09:30 ... 15:30), cumulative share by 10:00 / 10:30 / 11:00 / 12:00 / 13:00 / 14:00 /
                            15:00, median time
    Conditions: all, on_dir, vs_week, vs_day, open_zone (as conditional.py) and on_touch (whether the furthest level
    was already touched overnight).
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.conditional import day_table, labels, zone_names  # noqa: E402
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market  # noqa: E402
from research.pivots.rth_paths import day_paths  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
HALF = [f"{9 + (30 + 30 * k) // 60:02d}:{(30 + 30 * k) % 60:02d}" for k in range(13)]     # 09:30 ... 15:30
CUM = {"by_10:00": 30, "by_10:30": 60, "by_11:00": 90, "by_12:00": 150, "by_13:00": 210, "by_14:00": 270,
       "by_15:00": 330}
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def clock(bar):
    m = 570 + int(round(bar))
    return f"{m // 60:02d}:{m % 60:02d}"


def summarise(b):
    b = np.asarray(b)
    r = dict(n=len(b))
    if not len(b):
        return r
    hist = np.bincount(np.minimum(b // 30, 12), minlength=13) / len(b)
    r.update(zip(HALF, hist))
    r.update({k: (b < v).mean() for k, v in CUM.items()})
    r["median"] = clock(np.median(b))
    return r


def events(sym):
    m = Market(sym)
    t = day_table(m)
    lab = labels(t)
    x = t.rthO.to_numpy()
    k, r = t.rk.to_numpy().astype(int), t.rr.to_numpy().astype(int)
    hb = np.array([np.argmax(m.h[a:b]) for a, b in zip(k, r)])          # first bar of the RTH high
    lb = np.array([np.argmin(m.l[a:b]) for a, b in zip(k, r)])
    rows = []
    for typ, (names, fn) in TYPES.items():
        lv = fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())
        on = (t.onH.to_numpy()[:, None] >= lv) & (t.onL.to_numpy()[:, None] <= lv)
        conds = dict(lab, open_zone=np.array(zone_names(names))[(lv < x[:, None]).sum(axis=1)])
        fur, tch, ev, first = day_paths(m, t, lv)
        above = lv > x[:, None]
        for side, sel in (("up", above), ("down", ~above)):
            ii, jj = np.nonzero(fur & sel)
            d = pd.DataFrame({"day": ii, "level": np.array(names)[jj], "bar": first[ii, jj],
                              "on_touch": np.where(on[ii, jj], "yes", "no")})
            ext = pd.DataFrame({"day": np.arange(len(t)), "level": "RTH extreme",
                                "bar": hb if side == "up" else lb, "on_touch": ""})
            for e in (d, ext):
                e["type"], e["side"] = typ, side
                rows.append(e.join(pd.DataFrame(conds), on="day"))
    ev = pd.concat(rows, ignore_index=True)
    ev["date"] = t.index[ev.day]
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
                lv = gs.level.unique().tolist()
                for level in ["any level", "RTH extreme"] + [v for v in lv if v != "RTH extreme"]:
                    if level == "any level":
                        gl = gs[gs.level != "RTH extreme"]
                    else:
                        gl = gs[gs.level == level]
                    if level == "RTH extreme" and side == "both":
                        continue
                    for key in ["all", "on_touch", "on_dir", "vs_week", "vs_day", "open_zone"]:
                        if key == "on_touch" and level == "RTH extreme":
                            continue
                        groups = [("all", gl)] if key == "all" else list(gl[gl[key] != ""].groupby(key))
                        for val, gg in groups:
                            rows.append(dict(symbol=sym, type=typ, years=per, side=side, level=level, condition=key,
                                             value=val, **summarise(gg.bar.to_numpy())))
    T = pd.DataFrame(rows)
    T.to_csv(RESULTS / "rth_furthest_time.csv", index=False, float_format="%.4f")
    report(T)
    (RESULTS / "rth_timing_summary.txt").write_text("\n".join(OUT) + "\n")


def report(T):
    pd.set_option("display.width", 250)
    cols = ["n", "median"] + list(CUM)
    for typ in TYPES:
        for sym in SYMBOLS:
            q = T[(T.symbol == sym) & (T.type == typ) & (T.years == "all") & (T.condition == "all")]
            say(f"\n=== {sym.upper()} {typ}: time of the first touch of the furthest RTH level (all years)")
            s = q.set_index(["side", "level"])[cols + HALF].copy()
            s = s[s.n >= 30]
            s[list(CUM) + HALF] = (100 * s[list(CUM) + HALF]).round(1)
            say(s.to_string())


if __name__ == "__main__":
    main()
