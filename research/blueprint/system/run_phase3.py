"""Phase 3 - exit grid on Dev (PLAN §14).   python3 research/blueprint/system/run_phase3.py
Writes results/phase3_exits.txt, results/phase3_grid.csv, cache/phase3_cands_dev.parquet, results/frozen.json (exit part)."""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from system import core as K   # noqa: E402

pd.set_option("display.width", 250)
pd.set_option("display.max_rows", 200)
CACHE, RES = HERE / "cache", HERE / "results"

t0 = time.time()
days = pd.read_parquet(CACHE / "days_dev.parquet")
NARROW_IB = float(np.nanquantile(days.ib_w_atr, 1 / 3))
DEV_ATR = float(days.atr.median())
ctx = K.context("dev")
print(f"context {time.time() - t0:.0f}s; narrow IB {NARROW_IB:.4f} ATR; median Dev ATR {DEV_ATR:.2f}", flush=True)

rows, picks, cands = [], {}, []
for name in K.CANDS:
    c = K.add_day_features(K.candidates(ctx, name, NARROW_IB, "dev"), days)
    c["cand"] = name
    cands.append(c)
    for st in K.STOPS:
        for tg in K.TARGETS:
            for hd in K.HOLDS:
                tr = K.run_variant(ctx, c, st, tg, hd)
                fit, hold = tr[tr.sess <= K.FIT_END], tr[tr.sess > K.FIT_END]
                full = K.stats(tr)
                rows.append(dict(cand=name, stop=st, target=tg, hold=hd,
                                 fit_n=len(fit), fit_tot=fit.net.sum(), fit_net=fit.net.mean(),
                                 ho_n=len(hold), ho_net=hold.net.mean(), ho_tot=hold.net.sum(),
                                 **{k: full.get(k) for k in ("n", "per_mo", "win", "net", "t_net", "pf", "edge",
                                                            "t_edge", "yrs_pos", "usd_mo", "max_dd_usd", "risk", "mins")},
                                 net_h1=tr[tr.sess < K.HALF].net.mean(), net_h2=tr[tr.sess >= K.HALF].net.mean()))
    g = pd.DataFrame([r for r in rows if r["cand"] == name])
    elig = g[g.fit_n >= 30]
    best = elig.loc[elig.fit_tot.idxmax()]
    dflt = K.DEFAULT_EXIT[name]
    if best.ho_net > 0:
        pick, why = (best.stop, best.target, int(best.hold)), "best fit total, hold-out net > 0"
    else:
        pick, why = dflt, "best fit variant failed the hold-out; fell back to the 2b exit"
    picks[name] = dict(stop=pick[0], target=pick[1], hold=pick[2], why=why,
                       best_fit=f"{best.stop}/{best.target}/{int(best.hold)}", best_fit_ho_net=float(best.ho_net))
    print(name, picks[name], f"{time.time() - t0:.0f}s", flush=True)

grid = pd.DataFrame(rows)
grid.to_csv(RES / "phase3_grid.csv", index=False)
pd.concat(cands, ignore_index=True).to_parquet(CACHE / "phase3_cands_dev.parquet", index=False)
frozen = dict(narrow_ib_atr=NARROW_IB, dev_median_atr=DEV_ATR, exits=picks)
(RES / "frozen.json").write_text(json.dumps(frozen, indent=2))

cols = ["stop", "target", "hold", "fit_n", "fit_tot", "fit_net", "ho_n", "ho_net", "n", "per_mo", "win", "net", "t_net",
        "pf", "edge", "t_edge", "yrs_pos", "net_h1", "net_h2", "usd_mo", "max_dd_usd", "risk", "mins"]
txt = ["PHASE 3 - EXIT GRID ON DEV (PLAN §14). fit = Dev to 2023-07-09 (chooses), ho = 2023-07-10 -> 2025-07-09 (checks).",
       "Full-Dev columns are reported, not used to choose. edge = net - direction-neutral control.", ""]
for name in K.CANDS:
    g = grid[grid.cand == name].sort_values("fit_tot", ascending=False)
    txt += [f"{name} {K.CANDS[name]}   pick: {picks[name]}", g[cols].round(2).to_string(index=False), ""]
(RES / "phase3_exits.txt").write_text("\n".join(txt))
print("\n".join(txt))
print(f"total {time.time() - t0:.0f}s")
