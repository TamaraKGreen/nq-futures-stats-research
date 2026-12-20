"""Positive control: plant a known edge in the real 1h target and check the unchanged pipeline finds it.

On bars where feature `f` is in its top 30%, a share `p` of down-first outcomes is turned into up-first
(label +1, long +1 R, short -1 R); in its bottom 30% the reverse. Everything else (features, prices, costs,
k-NN, scoring) is untouched. Stage 1 (every single feature) and a few mixed sets are then scored on Select and
Confirm, exactly as in the real study.

    python3 plant.py range_used 0.10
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
rng = np.random.default_rng(11)
u = rng.random(len(x))
tg = {k: v.copy() for k, v in c["tg"].items()}
up = (x >= hi_q) & (tg["label"] == -1) & (u < p)
dn = (x <= lo_q) & (tg["label"] == 1) & (u < p)
tg["label"][up], tg["long_r"][up], tg["short_r"][up] = 1.0, 1.0, -1.0
tg["label"][dn], tg["long_r"][dn], tg["short_r"][dn] = -1.0, -1.0, 1.0
print(f"planted on {f}, p={p}: {up.sum()} outcomes flipped up, {dn.sum()} flipped down")

# What a perfect user of the plant could earn: long in the top 30%, short in the bottom 30% (gross, all bars).
top, bot = x >= hi_q, x <= lo_q
print("planted tails, mean gross R if traded the right way: top %.3f, bottom %.3f (cost about %.3f R)"
      % (np.nanmean(tg["long_r"][top]), np.nanmean(tg["short_r"][bot]), np.nanmean(1.0 / c["a14"])))


def score(cols):
    v = E.votes(c["X"][cols].to_numpy(), tg["label"], c["t0"], c["t1"], need=c["need"])
    out = {"features": "+".join(cols)}
    for s, m in (("select", c["sel"]), ("confirm", c["conf"])):
        r = E.score(v, m, tg, c["a14"])
        out.update({f"{s}_{k}": r[k] for k in ("n", "mean_r", "gross_r", "edge", "hit")})
    return out


sets = [[g] for g in F.ALL] + [F.DEFAULT_LC, ["rsi14", "atr_ratio", f], ["rsi14", "ema20_50", "atr_ratio", "delta24", f]]
df = pd.DataFrame([score(s) for s in sets]).sort_values("select_mean_r", ascending=False).reset_index(drop=True)
df.index += 1
df.to_csv(run.RES / f"plant_{f}_{p:.2f}.csv")
show = ["features", "select_mean_r", "select_gross_r", "select_edge", "confirm_mean_r", "confirm_edge"]
print(df[show].head(8).round(3).to_string())
row = df[df.features.str.contains(f)]
print("\nrows containing the planted feature (rank of 32):")
print(row[show].round(3).to_string())
print("planted single feature passes Select and Confirm (net > 0, edge > 0):",
      bool(((row.features == f) & (row.select_mean_r > 0) & (row.select_edge > 0) & (row.confirm_mean_r > 0)
            & (row.confirm_edge > 0)).any()))
