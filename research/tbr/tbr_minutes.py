"""
Do one-hour ranges that start on a minute ending in 1, 3 or 7 behave differently from ranges starting on other
minutes? NQ, every one-hour window starting each minute 07:00 .. 10:00 (New York time), measured as in
tbr_windows.py: break of the range, then traverse to the opposite end vs continuation one range beyond.

Groups
    1/3/7    start minute ends in 1, 3 or 7 (07:01, 07:03, 07:07, 07:11, ..., 09:57)
    :01/:03/:07   the strict subset 07:01 07:03 07:07 08:01 08:03 08:07 09:01 09:03 09:07
    other    every other start minute in the band
Time after the window: +168 min (all starts) and +408 min (starts whose +408 ends by 17:00, i.e. to 08:52).
All windows are scored on the same days. The test is a paired one: for each day, the group's average result minus
the other minutes' average result that same day, with a 95% block bootstrap (20-day blocks) over days. Neighbouring
starts share almost the same range, so comparing window counts would overstate the evidence; the per-day pairing
does not.

Run:  python3 research/tbr/tbr_minutes.py      writes research/tbr/tbr_minutes.json and tbr_minutes.csv
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from research.tbr.tbr_windows import day_rows, period
from research.tbr.tbr_placebo import load_days

OUT = Path(__file__).resolve().parent
STARTS = list(range(7 * 60, 10 * 60 + 1))
HZ = [("h168", 168), ("h408", 408)]
rng_ = np.random.default_rng(11)


def group(a):
    mm = a % 60
    if mm in (1, 3, 7):
        return "strict"
    return "137" if mm % 10 in (1, 3, 7) else "other"


def boot(x, n=3000, block=20):
    x = np.asarray(x, float)
    k = len(x)
    nb = int(np.ceil(k / block))
    st = rng_.integers(0, max(1, k - block), size=(n, nb))
    idx = (st[:, :, None] + np.arange(block)[None, None, :]).reshape(n, -1)[:, :k]
    m = x[idx].mean(1)
    return [round(float(np.percentile(m, 2.5)), 2), round(float(np.percentile(m, 97.5)), 2)]


if __name__ == "__main__":
    days = load_days()
    rows = []
    for a in STARTS:
        b = a + 60
        hz = [(lab, b + k) for lab, k in HZ if b + k <= 17 * 60]
        for date, (m, h, l) in days.items():
            r = day_rows(m, h, l, date, "NY", a, b, hz)
            if r:
                r["start"] = a
                rows.append(r)
    df = pd.DataFrame(rows)
    df["period"] = df.date.map(period)
    df["grp"] = df.start.map(group)
    out, per_start = {}, []
    for lab, _ in HZ:
        V = df[df[f"ok_{lab}"] == True]
        have = V.groupby("start").date.apply(set)
        common = set.intersection(*have.tolist())
        V = V[V.date.isin(common)].copy()
        V["brk"] = V[f"brk_{lab}"] == 1
        V["trav"] = np.where(V.brk, V[f"trav_{lab}"], np.nan)
        V["cont"] = np.where(V.brk, V[f"cont_{lab}"], np.nan)
        V["edge"] = V.trav - V.cont
        for (per, a), g in V[V.brk].groupby(["period", "start"]):
            per_start.append(dict(horizon=lab, period=per, start=a, grp=group(a), n=len(g),
                                  traverse=g.trav.mean() * 100, continuation=g.cont.mean() * 100, edge=g.edge.mean() * 100))
        out[lab] = {}
        for per in ("dev", "hold", "oot"):
            P = V[(V.period == per) & V.brk]
            daily = P.groupby(["date", "grp"])[["trav", "edge"]].mean().unstack("grp")
            res = {"days": int(daily.shape[0]), "starts": {g: int(V[V.grp == g].start.nunique()) for g in ("137", "strict", "other")}}
            for g in ("137", "strict"):
                both = daily.dropna(subset=[("trav", g), ("trav", "other")])
                if g == "137":   # 1/3/7 = every start ending in 1, 3 or 7, the strict ones included
                    t137 = P[P.grp.isin(["137", "strict"])].groupby("date")[["trav", "edge"]].mean()
                    oth = P[P.grp == "other"].groupby("date")[["trav", "edge"]].mean()
                    j = t137.join(oth, lsuffix="_g", rsuffix="_o", how="inner").sort_index()
                else:
                    j = pd.DataFrame({"trav_g": both[("trav", g)], "edge_g": both[("edge", g)],
                                      "trav_o": both[("trav", "other")], "edge_o": both[("edge", "other")]}).sort_index()
                dt = (j.trav_g - j.trav_o) * 100
                de = (j.edge_g - j.edge_o) * 100
                res[g] = dict(days=int(len(j)), traverse=round(j.trav_g.mean() * 100, 2), traverse_other=round(j.trav_o.mean() * 100, 2),
                              traverse_diff=round(dt.mean(), 2), traverse_diff_ci=boot(dt),
                              edge=round(j.edge_g.mean() * 100, 2), edge_other=round(j.edge_o.mean() * 100, 2),
                              edge_diff=round(de.mean(), 2), edge_diff_ci=boot(de))
            out[lab][per] = res
    pd.DataFrame(per_start).to_csv(OUT / "tbr_minutes.csv", index=False)
    (OUT / "tbr_minutes.json").write_text(json.dumps(out, indent=1))
    for lab, P in out.items():
        print(f"\n== time after window {lab.replace('h', '+')} min")
        for per, r in P.items():
            for g, nm in (("137", "ends 1/3/7"), ("strict", ":01/:03/:07")):
                x = r[g]
                print(f"{per:4s} {nm:12s} days {x['days']:4d} | traverse {x['traverse']:5.1f} vs {x['traverse_other']:5.1f} "
                      f"diff {x['traverse_diff']:+5.2f} {x['traverse_diff_ci']} | edge {x['edge']:+5.1f} vs {x['edge_other']:+5.1f} "
                      f"diff {x['edge_diff']:+5.2f} {x['edge_diff_ci']}")
