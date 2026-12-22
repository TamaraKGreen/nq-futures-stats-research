"""Overnight range size and the RTH pivots: how far RTH gets when the overnight was smaller / bigger than usual.

    python3 research/pivots/overnight_range.py

Descriptive only. NQ / ES / GC, days as in conditional.py, daily floor and Camarilla pivots.

    size        overnight (18:00-09:30) range / median overnight range of the previous 20 usable days:
                small < 0.75, normal 0.75-1.25, big 1.25-1.75, very big > 1.75;  "big+" = everything above 1.25
    direction   up / down = 09:30 open above / below the 18:00 open
    hit         RTH (09:30-16:00) trades at the level: RTH low <= level <= RTH high
    highest / lowest pivot hit     of the levels of one type hit in RTH ("none" if RTH hit no level)
    already     overnight traded at the level

Writes results/onr_hits.csv (one row per group x level), onr_groups.csv (one row per group), onr_summary.txt.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from research.pivots.conditional import day_table  # noqa: E402
from research.pivots.core import RESULTS, SYMBOLS, TYPES, Market, levels_for  # noqa: E402

RECENT = pd.Timestamp("2023-01-01")
SIZES = {"all": (0, 99), "small": (0, .75), "normal": (.75, 1.25), "big": (1.25, 1.75), "very big": (1.75, 99),
         "big+": (1.25, 99)}


def main():
    G, H = [], []
    for sym in SYMBOLS:
        t = day_table(Market(sym))
        t["onR"] = t.onH - t.onL
        t["ratio"] = t.onR / t.onR.rolling(20).median().shift(1)
        t["up"] = np.sign(t.rthO - t.onO)
        t = t[t.ratio.notna()]
        rel = lambda x: (x - t.pC) / t.pR  # noqa: E731  position vs prior close, in prior-day ranges
        t["rthR"] = t.rthH - t.rthL
        t["rthR_ratio"] = t.rthR / t.rthR.rolling(20).median().shift(1)
        t["new_hi"], t["new_lo"] = t.rthH > t.onH, t.rthL < t.onL
        for k in ("onH", "onL", "onO", "rthO", "rthH", "rthL", "rthC"):
            t["x_" + k] = rel(t[k])
        t["day_pct"] = t.onR / t.pR
        for yr in ("all", "2023+"):
            y = (t.index >= RECENT) | (yr == "all")
            for size, (a, b) in SIZES.items():
                for d, s in (("any", None), ("up", 1), ("down", -1)):
                    sel = y & (t.ratio >= a) & (t.ratio < b) & ((t.up == s) if s else True)
                    g = t[sel]
                    key = dict(symbol=sym, years=yr, size=size, direction=d)
                    n = len(g)
                    if n < 20:
                        continue
                    G.append(dict(key, days=n, share=n / y.sum(), on_vs_prior=g.day_pct.median(),
                                  on_pts_recent=t.onR.tail(60).median(), rth_range_ratio=g.rthR_ratio.median(),
                                  rth_vs_prior=(g.rthR / g.pR).median(), new_hi=g.new_hi.mean(), new_lo=g.new_lo.mean(),
                                  neither=(~g.new_hi & ~g.new_lo).mean(), both=(g.new_hi & g.new_lo).mean(),
                                  close_up=(g.rthC > g.rthO).mean(),
                                  **{k: g[k].median() for k in g.columns if k.startswith("x_")}))
                    for typ in TYPES:
                        names, lv = levels_for(g, typ)
                        lo, hi = g.rthL.to_numpy()[:, None], g.rthH.to_numpy()[:, None]
                        hit = (lo <= lv) & (lv <= hi)
                        on = (g.onL.to_numpy()[:, None] <= lv) & (lv <= g.onH.to_numpy()[:, None])
                        any_ = hit.any(1)
                        top = np.where(any_, hit.shape[1] - 1 - hit[:, ::-1].argmax(1), -1)
                        bot = np.where(any_, hit.argmax(1), -1)
                        pos = np.median((lv - g.pC.to_numpy()[:, None]) / g.pR.to_numpy()[:, None], axis=0)
                        for j, nm in enumerate(names):
                            H.append(dict(key, type=typ, level=nm, days=n, pos=pos[j], hit=hit[:, j].mean(),
                                          already=on[:, j].mean(), day_hit=(hit | on)[:, j].mean(),
                                          highest=(top == j).mean(), lowest=(bot == j).mean(), none=(~any_).mean()))
    G, H = pd.DataFrame(G), pd.DataFrame(H)
    G.to_csv(RESULTS / "onr_groups.csv", index=False, float_format="%.4f")
    H.to_csv(RESULTS / "onr_hits.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 250)
    out = [G[G.years == "all"].drop(columns="years").round(2).to_string(index=False)]
    for sym in SYMBOLS:
        for typ in TYPES:
            q = H[(H.years == "all") & (H.symbol == sym) & (H.type == typ)]
            for v in ("hit", "highest", "lowest"):
                p = q.pivot_table(index=["size", "direction"], columns="level", values=v, sort=False) * 100
                out.append(f"=== {sym} {typ}: {v} (% of days)\n" + p.round(1).to_string())
    (RESULTS / "onr_summary.txt").write_text("\n\n".join(out) + "\n")


if __name__ == "__main__":
    main()
