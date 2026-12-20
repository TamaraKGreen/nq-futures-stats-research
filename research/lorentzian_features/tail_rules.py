"""Exploratory (outside PLAN.md): direct tail rules on the REAL target, the method the positive control showed can
detect an edge of the planted size.

For each feature: trade only its top 30% and bottom 30% (quantiles from Select). Direction is chosen on Select:
'trend' = long top / short bottom, 'fade' = short top / long bottom, whichever has the higher Select net R. Then
Confirm is scored with that frozen choice. Same target, sequential trades and costs as the study.

    LC_TF=1h python3 tail_rules.py
"""
import numpy as np
import pandas as pd

import engine as E
import features as F
import run

c = run.ctx()
rows = []
for f in F.ALL:
    x = c["X"][f].to_numpy()
    xs = x[c["sel"]]
    hi_q, lo_q = np.nanquantile(xs, 0.7), np.nanquantile(xs, 0.3)
    best = None
    for name, sgn in (("trend", 1.0), ("fade", -1.0)):
        v = np.where(x >= hi_q, 8.0 * sgn, np.where(x <= lo_q, -8.0 * sgn, 0.0))
        s = E.score(v, c["sel"], c["tg"], c["a14"])
        if best is None or s["mean_r"] > best[2]["mean_r"]:
            best = (name, v, s)
    name, v, s = best
    k = E.score(v, c["conf"], c["tg"], c["a14"])
    rows.append({"feature": f, "family": F.FAMILY_OF[f], "direction": name,
                 "select_n": s["n"], "select_gross_r": s["gross_r"], "select_mean_r": s["mean_r"],
                 "select_edge": s["edge"], "confirm_n": k["n"], "confirm_gross_r": k["gross_r"],
                 "confirm_mean_r": k["mean_r"], "confirm_edge": k["edge"]})
df = pd.DataFrame(rows).sort_values("select_mean_r", ascending=False)
df.to_csv(run.RES / "explore_tail_rules.csv", index=False)
print(df.round(3).to_string(index=False))
ok = df[(df.select_mean_r > 0) & (df.select_edge > 0)]
print(f"\npositive on Select (net and edge): {len(ok)} of {len(df)}")
print(f"of those, positive on Confirm (net and edge): {int(((ok.confirm_mean_r > 0) & (ok.confirm_edge > 0)).sum())}")
print("corr Select vs Confirm gross: %.2f" % df.select_gross_r.corr(df.confirm_gross_r))
