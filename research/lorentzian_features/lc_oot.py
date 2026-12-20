"""Single OOT run of the frozen picks in PLAN.md (optimiser grid section). Usage: python3 lc_oot.py <tf>"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lc_grid as G  # noqa: E402
import lc_replica as R  # noqa: E402
from lc_grid_report import DEFAULT, load  # noqa: E402
from lc_null import run_cfg  # noqa: E402

OOT = ("2025-07-10", "2026-11-25")


def main(tf, n_shift=50):
    d = load(tf)
    d = d[(d.sel_n >= 100) & (d.conf_n >= 30)].copy()
    dm = np.ones(len(d), bool)
    for k, v in DEFAULT.items():
        dm &= (d[k] == v).to_numpy()
    d["both_usd"] = d.sel_usd + d.conf_usd
    picks = {"A optimiser pick": d.sort_values("sel_usd").iloc[-1:], "B default": d[dm],
             "C best Select+Confirm": d.sort_values("both_usd").iloc[-1:],
             "D top-100 basket": d.sort_values("sel_usd").iloc[-100:]}
    bars = pd.read_parquet(G.HERE / "cache" / f"nq_{tf}_2020_2026_adj.parquet")
    M = R.Market(bars, [OOT])
    feats = {n: R.feature(bars, n) for n in G.MENU}
    shifts = np.random.default_rng(11).integers(M.c.size // 10, M.c.size - M.c.size // 10, n_shift)
    preds = {}
    rows = []
    for name, cf in picks.items():
        real, null, ntr, pfs = [], [], [], []
        for _, r in cf.iterrows():
            key = (r.features, int(r.k))
            if key not in preds:
                F = np.column_stack([feats[n] for n in r.features.split("+")])
                preds[key] = R.predict(F, M.c, np.array([int(r.k)]), G.WINDOW)[0]
            o = run_cfg(M, preds[key], r)[0]
            real.append(o[2] * 20); ntr.append(o[0]); pfs.append(o[3] / o[4] if o[4] else np.nan)
            null.append([run_cfg(M, preds[key], r, int(s))[0, 2] * 20 for s in shifts])
        real = np.mean(real); null = np.mean(np.array(null), axis=0)
        r0 = cf.iloc[-1]
        rows.append(dict(tf=tf, pick=name, settings="" if len(cf) > 1 else
                         f"{r0.features}, k={r0.k}, vol={r0.vol_filter}, regime={r0.regime}, adx={r0.adx_filter}, "
                         f"ema200={r0.ema200}, kernel={r0.kernel}, exit={r0.exit}, stop/tp={r0.stop_tp}",
                         sel_usd=cf.sel_usd.mean(), conf_usd=cf.conf_usd.mean(), oot_trades=np.mean(ntr),
                         oot_usd=real, oot_pf=np.nanmean(pfs), oot_null_median=np.median(null),
                         oot_beats_null=(real > null).mean()))
        print(rows[-1], flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(G.OUT / f"oot_{tf}.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1])
