"""Why did the pipeline miss the planted edge? Separates the scoring from the 8-neighbour vote.

    python3 plant_diag.py range_used 0.10

(a) Direct rule on the planted feature: long in its top 30%, short in its bottom 30%, same sequential scoring.
    If this finds the plant, the scoring code works.
(b) k-NN on the planted feature alone with k = 8, 32, 128 and two vote thresholds (75% agreement, simple majority).
(c) The same k / threshold grid on the REAL target (no plant) for the default set and two top single features
    (exploratory, outside PLAN.md).
"""
import sys

import numpy as np
import pandas as pd

import engine as E
import features as F
import run

f, p = sys.argv[1], float(sys.argv[2])
c = run.ctx()
x = c["X"][f].to_numpy()
hi_q, lo_q = np.nanquantile(x, 0.7), np.nanquantile(x, 0.3)
u = np.random.default_rng(11).random(len(x))
real = c["tg"]
tg = {k: v.copy() for k, v in real.items()}
up = (x >= hi_q) & (tg["label"] == -1) & (u < p)
dn = (x <= lo_q) & (tg["label"] == 1) & (u < p)
tg["label"][up], tg["long_r"][up], tg["short_r"][up] = 1.0, 1.0, -1.0
tg["label"][dn], tg["long_r"][dn], tg["short_r"][dn] = -1.0, -1.0, 1.0


def both(v, target, thr):
    out = {}
    for s, m in (("select", c["sel"]), ("confirm", c["conf"])):
        r = E.score(v, m, target, c["a14"], vote_min=thr)
        out.update({f"{s}_{k}": r.get(k, np.nan) for k in ("n", "mean_r", "gross_r", "edge")})
    return out


rows = []
rule = np.where(x >= hi_q, 8.0, np.where(x <= lo_q, -8.0, 0.0))
rows.append(dict(test="direct rule", target="planted", k="-", thr="-", **both(rule, tg, 4)))
rows.append(dict(test="direct rule", target="real", k="-", thr="-", **both(rule, real, 4)))
for target_name, target, sets in (("planted", tg, [[f]]),
                                  ("real", real, [[f], F.DEFAULT_LC, ["rsi14"], ["delta24"]])):
    for cols in sets:
        for k in (8, 32, 128):
            v = E.votes(c["X"][cols].to_numpy(), target["label"], c["t0"], c["t1"], k=k, need=c["need"])
            for name, thr in (("75%", k // 2), ("majority", 1)):
                rows.append(dict(test="+".join(cols) if len(cols) < 3 else "DEFAULT", target=target_name, k=k,
                                 thr=name, **both(v, target, thr)))
df = pd.DataFrame(rows)
df.to_csv(run.RES / f"plant_diag_{f}_{p:.2f}.csv", index=False)
show = ["test", "target", "k", "thr", "select_n", "select_gross_r", "select_mean_r", "select_edge",
        "confirm_gross_r", "confirm_mean_r", "confirm_edge"]
print(df[show].round(3).to_string(index=False))
