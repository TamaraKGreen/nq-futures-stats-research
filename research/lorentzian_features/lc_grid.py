"""Optimiser-sized grid over the indicator's own settings, using lc_replica (the free script's logic).

Usage: python3 lc_grid.py <tf>      tf in 1h, 15min, 5min      -> results/optimiser/grid_<tf>.parquet

Picked on Select (2020 -> 2023), reported on Confirm (2024-01-01 -> 2025-07-09). OOT bars are not scored here.
"""
import itertools
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lc_replica as R  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "results" / "optimiser"
SPLITS = [("2020-01-01", "2024-01-01"), ("2024-01-01", "2025-07-10")]  # select, confirm
KS = np.array([4, 8, 16, 32])
WINDOW = 2000
MENU = list(R.FEATURE_MENU)

RULES = []
for vol, reg, adx, ema_on, kern, dyn, stop in itertools.product(
        (True, False), (None, -0.1, 0.1), (None, 20), (False, True), ("rate", "smooth", "off"), (False, True),
        ((0.0, 0.0), (1.5, 3.0), (2.0, 2.0))):
    if dyn and (ema_on or kern == "smooth"):
        continue  # the script falls back to strict exits here: identical to the strict row
    RULES.append((vol, reg, adx, ema_on, kern, dyn, stop))

_M = None
_F = None


def _init(tf):
    global _M, _F
    bars = pd.read_parquet(HERE / "cache" / f"nq_{tf}_2020_2026_adj.parquet")
    _M = R.Market(bars, SPLITS)
    _F = {n: R.feature(bars, n) for n in MENU}
    _M._filt = {}
    for vol, reg, adx in itertools.product((True, False), (None, -0.1, 0.1), (None, 20)):
        _M._filt[(vol, reg, adx)] = _M.filt(vol, reg, adx)


def _work(fs):
    F = np.column_stack([_F[n] for n in fs])
    P = R.predict(F, _M.c, KS, WINDOW)
    rows = []
    for ki, k in enumerate(KS):
        for vol, reg, adx, ema_on, kern, dyn, (sl, tp) in RULES:
            out = _M.run(P[ki], _M._filt[(vol, reg, adx)], smoothing=(kern == "smooth"), use_kernel=(kern != "off"),
                         dynamic=dyn, ema_on=ema_on, sl=sl, tp=tp)
            rows.append(("+".join(fs), len(fs), int(k), vol, "off" if reg is None else str(reg), "off" if adx is None else str(adx),
                         ema_on, kern, "dynamic" if dyn else "strict", f"{sl}/{tp}" if sl else "none",
                         *out[0], *out[1]))
    return rows


COLS = ["features", "n_feats", "k", "vol_filter", "regime", "adx_filter", "ema200", "kernel", "exit", "stop_tp"]
COLS += [f"{s}_{m}" for s in ("sel", "conf") for m in ("n", "gross", "net", "win", "loss")]


def main(tf):
    OUT.mkdir(parents=True, exist_ok=True)
    sets = [fs for r in (2, 3, 4, 5) for fs in itertools.combinations(MENU, r)]
    if os.environ.get("LC_QUICK"):
        sets = sets[:4]
    t0 = time.time()
    rows = []
    with ProcessPoolExecutor(4, initializer=_init, initargs=(tf,)) as ex:
        for i, r in enumerate(ex.map(_work, sets, chunksize=1)):
            rows += r
            if i % 20 == 0:
                print(f"{tf}: {i + 1}/{len(sets)} sets, {time.time() - t0:.0f}s", flush=True)
    df = pd.DataFrame(rows, columns=COLS)
    df.to_parquet(OUT / f"grid_{tf}.parquet", index=False)
    print(f"{tf}: {len(df)} configurations in {time.time() - t0:.0f}s", flush=True)


if __name__ == "__main__":
    main(sys.argv[1])
