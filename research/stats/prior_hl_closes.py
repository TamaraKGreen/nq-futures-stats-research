"""
Previous day / week high and low: how often they are hit and where price closes. NQ, 2010 -> 2026-12-09.

    python3 research/stats/prior_hl_closes.py      # writes research/output/level_hits/prior_hl_closes.csv

Scopes: RTH (09:30-16:00, RTH close) | full day (18:00-17:00, 17:00 close) | full week (Sun 18:00 - Fri 17:00, Friday close)
Hit = the level traded inside the scope's high-low range. Same days as level_hits.py; weeks as pivots/core.py (no rolls,
no weeks after a roll, 3+ days). Exact-tie closes count as neither above nor below.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.pivots.core import Market
from research.stats.level_hits import DEV_END, HOLD_END, LEVELS, OUT, build


def main():
    m = Market("nq")
    rows = []
    for x in build("nq"):
        p = dict(zip(LEVELS, x["p"])); r = m.day.loc[x["date"]]
        for nm, H, L, C in (("RTH", x["h"].max(), x["l"].min(), x["c"][-1]), ("full day", r.H, r.L, r.C)):
            rows += [(x["date"], nm, k, H, L, C, p[k]) for k in ("PDH", "PDL", "PWH", "PWL")]
    w = m.week
    pH, pL = w.H.shift(1), w.L.shift(1)
    for d in w.index[w.ok]:
        rows += [(d, "full week", k, w.H[d], w.L[d], w.C[d], v) for k, v in (("PWH", pH[d]), ("PWL", pL[d]))]
    t = pd.DataFrame(rows, columns=["date", "scope", "level", "H", "L", "C", "p"]).dropna()
    t["hit"] = (t.L <= t.p) & (t.p <= t.H)
    t["above"], t["below"] = t.C > t.p, t.C < t.p
    t["period"] = np.where(t.date <= DEV_END, "dev", np.where(t.date <= HOLD_END, "holdout", "oot"))
    out = []
    for (s, k), g in t.groupby(["scope", "level"], sort=False):
        h = g[g.hit]
        r = dict(scope=s, level=k, n=len(g), hits=len(h), hit=g.hit.mean(), hit_close_above=h.above.mean(),
                 hit_close_below=h.below.mean(), all_close_above=g.above.mean(), all_close_below=g.below.mean())
        for q in ("dev", "holdout", "oot"):
            y = g[g.period == q]
            r[f"hit_{q}"], r[f"hit_close_above_{q}"] = y.hit.mean(), y[y.hit].above.mean()
        out.append(r)
    o = pd.DataFrame(out)
    pc = [c for c in o if c not in ("scope", "level", "n", "hits")]
    o[pc] = (o[pc] * 100).round(1)
    o.to_csv(OUT / "prior_hl_closes.csv", index=False)
    print(o.to_string())
    pairs = []
    for s, a, b in (("RTH", "PDH", "PDL"), ("full day", "PDH", "PDL"), ("RTH", "PWH", "PWL"), ("full day", "PWH", "PWL"), ("full week", "PWH", "PWL")):
        z = t[t.scope == s].pivot(index="date", columns="level", values="hit")[[a, b]].dropna()
        u, v = z[a].astype(bool), z[b].astype(bool)
        pairs.append(dict(scope=s, pair=f"{a} / {b}", n=len(z), **{k: round(q.mean() * 100, 1) for k, q in dict(either=u | v, both=u & v, only_high=u & ~v, only_low=v & ~u, neither=~u & ~v).items()}))
    pairs = pd.DataFrame(pairs)
    pairs.to_csv(OUT / "prior_hl_pairs.csv", index=False)
    print(pairs.to_string())


if __name__ == "__main__":
    main()
