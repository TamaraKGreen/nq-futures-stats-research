"""Single lockbox run (NQ 2012-2019, 5min) of 5min pick C, pre-registered in PLAN.md. Default run for reference."""
import sys
from pathlib import Path
from types import SimpleNamespace as NS

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[1]))
import lc_grid as G  # noqa: E402
import lc_replica as R  # noqa: E402
from lc_null import run_cfg  # noqa: E402

LOCK = ("2012-01-01", "2020-01-01")
PICKS = {
    "C (5min pick)": NS(features="ADX20+ADX14", k=4, vol_filter=False, regime="0.1", adx_filter="20", ema200=False,
                        kernel="smooth", exit="strict", stop_tp="none"),
    "B default (reference)": NS(features="RSI14+RSI9+WT10_11+CCI20+ADX20", k=8, vol_filter=True, regime="-0.1",
                                adx_filter="off", ema200=False, kernel="rate", exit="strict", stop_tp="none"),
}


def bars_5min():
    out = HERE / "cache" / "nq_5min_2011_2019_raw.parquet"
    if out.exists():
        return pd.read_parquet(out)
    from research.scripts.build_15y import load_15y, resample
    m = load_15y("nq")
    m = m[(m.sess >= "2011-01-01") & (m.sess <= "2019-12-31")]
    m = m[m.groupby("sess").ts.transform("size") >= 1200]
    h = resample(m, "5min").drop(columns="symbol").sort_values("ts").reset_index(drop=True)
    h.to_parquet(out, index=False)
    return h


def main(n_shift=100):
    bars = bars_5min()
    M = R.Market(bars, [LOCK])
    inside = M.split == 0
    c = M.c[inside]
    print(f"bars {len(bars)}, lockbox bars {inside.sum()}, {bars.ts.iloc[0]} -> {bars.ts.iloc[-1]}")
    bh_pts = c[-1] - c[0]
    print(f"buy and hold (raw front-month close to close): {bh_pts:+.2f} pts = ${bh_pts * 20:+,.0f}")
    shifts = np.random.default_rng(13).integers(M.c.size // 10, M.c.size - M.c.size // 10, n_shift)
    rows = []
    for name, r in PICKS.items():
        F = np.column_stack([R.feature(bars, n) for n in r.features.split("+")])
        P = R.predict(F, M.c, np.array([r.k]), G.WINDOW)[0]
        o = run_cfg(M, P, r)[0]
        null = np.array([run_cfg(M, P, r, int(s))[0, 2] * 20 for s in shifts])
        n, gross, net, win, loss = o
        row = dict(pick=name, trades=int(n), gross_usd=gross * 20, net_usd=net * 20,
                   pf=win / loss if loss else np.nan, pts_per_trade=net / n if n else np.nan,
                   net_per_year=net * 20 / 8, null_median=np.median(null), null_p95=np.percentile(null, 95),
                   beats_null=(net * 20 > null).mean())
        row["pass"] = bool(row["net_usd"] > 0 and row["beats_null"] >= 0.95)
        rows.append(row)
        print(row, flush=True)
    pd.DataFrame(rows).assign(buy_hold_usd=bh_pts * 20).to_csv(G.OUT / "lockbox_5min.csv", index=False)


if __name__ == "__main__":
    main()
