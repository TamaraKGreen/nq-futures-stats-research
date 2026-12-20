"""Does the neighbour model add anything beyond the filters, kernel, exits and market drift?

For chosen settings, re-run with the model's prediction series circularly shifted by a random offset (same
persistence and long/short mix, no alignment with prices). Everything else stays aligned. If the real result does not
beat most shifted results, the profit comes from the rules around the model, or from the market going up.

Usage: python3 lc_null.py <tf> [n_top] [n_shift]   -> results/optimiser/null_<tf>.csv
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lc_grid as G  # noqa: E402
import lc_replica as R  # noqa: E402
from lc_grid_report import DEFAULT, load  # noqa: E402

USD = 20.0


def run_cfg(M, P, r, shift=0):
    p = np.roll(P, shift) if shift else P
    reg = None if r.regime == "off" else float(r.regime)
    adx = None if r.adx_filter == "off" else float(r.adx_filter)
    sl, tp = (0.0, 0.0) if r.stop_tp == "none" else map(float, r.stop_tp.split("/"))
    return M.run(p, M.filt(bool(r.vol_filter), reg, adx), smoothing=r.kernel == "smooth", use_kernel=r.kernel != "off",
                 dynamic=r.exit == "dynamic", ema_on=bool(r.ema200), sl=sl, tp=tp)


def main(tf, n_top=100, n_shift=50):
    d = load(tf)
    d = d[(d.sel_n >= 100) & (d.conf_n >= 30)]
    dm = np.ones(len(d), bool)
    for k, v in DEFAULT.items():
        dm &= (d[k] == v).to_numpy()
    cfgs = pd.concat([d[dm], d.sort_values("sel_usd", ascending=False).head(n_top)])
    bars = pd.read_parquet(G.HERE / "cache" / f"nq_{tf}_2020_2026_adj.parquet")
    M = R.Market(bars, G.SPLITS)
    feats = {n: R.feature(bars, n) for n in G.MENU}
    rng = np.random.default_rng(7)
    N = M.c.size
    shifts = rng.integers(N // 10, N - N // 10, n_shift)
    preds = {}
    rows = []
    for i, (_, r) in enumerate(cfgs.iterrows()):
        key = (r.features, int(r.k))
        if key not in preds:
            F = np.column_stack([feats[n] for n in r.features.split("+")])
            preds[key] = R.predict(F, M.c, np.array([int(r.k)]), G.WINDOW)[0]
        P = preds[key]
        real = run_cfg(M, P, r)
        sh = np.array([run_cfg(M, P, r, int(s))[:, 2] for s in shifts]) * USD  # net $ per split
        rows.append(dict(rank=("default" if i == 0 else i), features=r.features, k=r.k, vol=r.vol_filter, regime=r.regime,
                         adx=r.adx_filter, ema200=r.ema200, kernel=r.kernel, exit=r.exit, stop_tp=r.stop_tp,
                         sel_usd=real[0, 2] * USD, sel_shift_median=np.median(sh[:, 0]),
                         sel_beats_pct=(real[0, 2] * USD > sh[:, 0]).mean(),
                         conf_usd=real[1, 2] * USD, conf_shift_median=np.median(sh[:, 1]),
                         conf_beats_pct=(real[1, 2] * USD > sh[:, 1]).mean()))
        if i % 10 == 0:
            print(tf, i, rows[-1], flush=True)
    out = pd.DataFrame(rows)
    out.to_csv(G.OUT / f"null_{tf}.csv", index=False)
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    main(a[0], *(int(x) for x in a[1:]))
