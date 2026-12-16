"""Descriptive statistics for floor and Camarilla pivots, daily and weekly, NQ / ES / GC.

    python3 research/pivots/descriptive.py

Plain frequencies - how often, where and when - with no comparison against chance or other levels.
Periods, levels and roll handling as in core.py (futures day 18:00-17:00 ET; week Sunday 18:00 - Friday 17:00;
levels from the prior day / week). Every table is given for all years ("all") and for 2023-2026 ("2023+").

Writes research/pivots/results/desc_*.csv and desc_summary.txt:
    desc_levels.csv     per level: % of periods touched, % closed beyond it, % closed beyond it when touched,
                        % touched again after being crossed... (see columns)
    desc_by_weekday.csv daily levels: % touched by weekday of the session
    desc_open_zone.csv  where the period opens between levels, and % touch of each level given that opening zone
    desc_close_zone.csv where the period closes between levels
    desc_extremes.csv   furthest level reached above and below (the period's high / low zone)
Timing (hour of day / weekday of the first touch, and odds of a touch later if untouched so far) is in
timing_day.csv / timing_week.csv from analysis.py.

Definitions
    touched        the period's high (levels above the open) / low (levels below the open) reached the level
    closed beyond  the period closed on the far side of the level from the open (above a level that was above the
                   open, below one that was below); for the centre level (PP / Camarilla C): closed on the other
                   side of it from the open
    zone           the gap between two adjacent levels, e.g. "R1-R2"; "<S5" / ">R5" beyond the outermost
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
WD = ["Mon", "Tue", "Wed", "Thu", "Fri"]
OUT = []


def say(s=""):
    print(s)
    OUT.append(str(s))


def zone_names(names):
    return [f"<{names[0]}"] + [f"{a}-{b}" for a, b in zip(names[:-1], names[1:])] + [f">{names[-1]}"]


def zone_of(lv, x):
    """Index of the zone x falls in (0 = below the lowest level)."""
    return (lv < x[:, None]).sum(axis=1)


def frames():
    rows_l, rows_w, rows_o, rows_c, rows_e = [], [], [], [], []
    for sym in SYMBOLS:
        m = Market(sym)
        for kind in ("day", "week"):
            t = m.periods(kind)
            O, H, L, C = (t[k].to_numpy() for k in ("O", "H", "L", "C"))
            for typ, (names, fn) in TYPES.items():
                lv = fn(t.pH.to_numpy(), t.pL.to_numpy(), t.pC.to_numpy())
                zn = zone_names(names)
                above = lv > O[:, None]
                touched = np.where(above, H[:, None] >= lv, L[:, None] <= lv)
                beyond = np.where(above, C[:, None] > lv, C[:, None] < lv)
                oz, cz = zone_of(lv, O), zone_of(lv, C)
                hz = (lv <= H[:, None]).sum(axis=1)      # number of levels at or below the high
                lz = (lv < L[:, None]).sum(axis=1)       # number of levels below the low
                for per in ("all", "2023+"):
                    mk = np.ones(len(t), bool) if per == "all" else (t.index >= RECENT)
                    n = mk.sum()
                    base = dict(symbol=sym, kind=kind, type=typ, years=per, periods=n)
                    for j, nm in enumerate(names):
                        tj, bj, aj = touched[mk, j], beyond[mk, j], above[mk, j]
                        rows_l.append(dict(**base, level=nm,
                                           opened_below_it=aj.mean(),
                                           touched=tj.mean(),
                                           closed_beyond=bj.mean(),
                                           closed_beyond_if_touched=bj[tj].mean() if tj.any() else np.nan,
                                           touched_if_opened_below=tj[aj].mean() if aj.any() else np.nan,
                                           touched_if_opened_above=tj[~aj].mean() if (~aj).any() else np.nan))
                        if kind == "day":
                            wd = t.index.dayofweek.to_numpy()[mk]
                            r = dict(**base, level=nm)
                            for i, d in enumerate(WD):
                                r[d] = tj[wd == i].mean()
                            rows_w.append(r)
                    o = pd.Series(oz[mk]).value_counts(normalize=True)
                    c = pd.Series(cz[mk]).value_counts(normalize=True)
                    for z, zname in enumerate(zn):
                        rows_c.append(dict(**base, zone=zname, open_share=o.get(z, 0.0), close_share=c.get(z, 0.0)))
                        sel = mk & (oz == z)
                        if sel.sum():
                            r = dict(**base, open_zone=zname, opens=int(sel.sum()), open_share=sel.mean() / mk.mean())
                            for j, nm in enumerate(names):
                                r[nm] = touched[sel, j].mean()
                            r["close_up"] = (C[sel] > O[sel]).mean()
                            rows_o.append(r)
                    hi = pd.Series(hz[mk]).value_counts(normalize=True)
                    lo = pd.Series(lz[mk]).value_counts(normalize=True)
                    for k in range(len(names) + 1):
                        # high reached level k-1 but not level k (k = 0: high below the lowest level)
                        rows_e.append(dict(**base, highest_reached=names[k - 1] if k else f"below {names[0]}",
                                           high_share=hi.get(k, 0.0),
                                           lowest_reached=names[k] if k < len(names) else f"above {names[-1]}",
                                           low_share=lo.get(k, 0.0)))
    return (pd.DataFrame(rows_l), pd.DataFrame(rows_w), pd.DataFrame(rows_o), pd.DataFrame(rows_c),
            pd.DataFrame(rows_e))


def main():
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 1000)
    pd.set_option("display.max_columns", 40)
    lv, wd, oz, cz, ex = frames()
    for name, df in (("levels", lv), ("by_weekday", wd), ("open_zone", oz), ("close_zone", cz), ("extremes", ex)):
        df.to_csv(RESULTS / f"desc_{name}.csv", index=False, float_format="%.4f")

    pct = lambda d: (100 * d).round(1)  # noqa: E731
    for kind in ("day", "week"):
        for typ, (names, _) in TYPES.items():
            say(f"\n=== {kind.upper()} {typ}: % of {kind}s touched / closed beyond / closed beyond when touched "
                f"(all years | 2023+)")
            x = lv[(lv.kind == kind) & (lv.type == typ)]
            p = x.pivot_table(index="level", columns=["symbol", "years"],
                              values=["touched", "closed_beyond", "closed_beyond_if_touched"], sort=False)
            p = p.reindex(names[::-1])
            say(pct(p).to_string())
            if kind == "day":
                say(f"\n    % touched by weekday ({typ}, all years)")
                w = wd[(wd.type == typ) & (wd.years == "all")].set_index(["symbol", "level"])[WD]
                say(pct(w).to_string())
            say(f"\n    where the {kind} closes (share of {kind}s by zone, all years)")
            z = cz[(cz.kind == kind) & (cz.type == typ) & (cz.years == "all")].pivot_table(
                index="zone", columns="symbol", values="close_share", sort=False)
            say(pct(z[z.max(axis=1) > 0.001]).to_string())
            say(f"\n    highest level reached by the {kind}'s high / lowest by its low (share of {kind}s, all years)")
            e = ex[(ex.kind == kind) & (ex.type == typ) & (ex.years == "all")]
            say(pct(e.pivot_table(index="highest_reached", columns="symbol", values="high_share", sort=False)).to_string())
            say(pct(e.pivot_table(index="lowest_reached", columns="symbol", values="low_share", sort=False)).to_string())
            say(f"\n    opening zone and % touch of each level from it (NQ, all years; zones with >= 2% of {kind}s)")
            o = oz[(oz.kind == kind) & (oz.type == typ) & (oz.years == "all") & (oz.symbol == "nq") &
                   (oz.open_share >= 0.02)]
            cols = ["open_zone", "opens", "open_share"] + [n for n in names[::-1] if o[n].max() >= 0.01] + ["close_up"]
            q = o[cols].set_index("open_zone")
            q.iloc[:, 1:] = pct(q.iloc[:, 1:])
            say(q.to_string())
    (RESULTS / "desc_summary.txt").write_text("\n".join(OUT) + "\n")


if __name__ == "__main__":
    main()
