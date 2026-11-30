"""Volatility-signal study, parts 1 (direction / swing) and 2 (move size).

    python3 "Vix and Volatility study/vol_signals/build_daily.py"    # once: roll-adjusted daily NQ/ES
    python3 "Vix and Volatility study/vol_signals/study.py"

Writes CSVs to Vix and Volatility study/vol_signals/results/.

Timing: a signal on date t uses index closes of t (16:00-16:15 New York). Entry is the futures session close of t
(17:00). Forward h-day return = close[t+h] / close[t] - 1 on the roll-adjusted series.

Samples: dev = through 2022-12-31, oot = 2023-01-01 on. Thresholds come from the chart (not fitted here); quintile
edges are fitted on dev only and applied unchanged to oot.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(STUDY))
from vol_signals.signals import SIGNALS, events, load_features  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
DEV_END = pd.Timestamp("2022-12-31")
HORIZONS = (1, 5, 10, 20)
RNG = np.random.default_rng(7)


def period_of(dates):
    return np.where(dates <= DEV_END, "dev", "oot")


def forward_table(fut):
    """Per symbol and date: forward returns, worst/best excursion before each horizon, next-day move fields."""
    out = []
    for sym, d in fut.groupby("symbol"):
        d = d.set_index("date").sort_index()
        c, h, lo = d.close, d.high, d.low
        r = pd.DataFrame(index=d.index)
        r["symbol"] = sym
        for k in HORIZONS:
            r[f"ret{k}"] = c.shift(-k) / c - 1
            fut_low = pd.concat([lo.shift(-j) for j in range(1, k + 1)], axis=1).min(axis=1)
            fut_high = pd.concat([h.shift(-j) for j in range(1, k + 1)], axis=1).max(axis=1)
            r[f"mae{k}"] = fut_low / c - 1
            r[f"mfe{k}"] = fut_high / c - 1
        dret = np.log(c).diff()
        r["rv5"] = pd.concat([dret.shift(-j) for j in range(1, 6)], axis=1).std(axis=1) * np.sqrt(252)
        r["next_range"] = (h.shift(-1) - lo.shift(-1)) / c
        r["next_absret"] = (c.shift(-1) / c - 1).abs()
        r["next_ret"] = c.shift(-1) / c - 1
        r["next_rth_gap"] = d.rth_open.shift(-1) / c - 1
        # Expected Volatility window (18:00 -> 15:59 of the next session), anchored on today's close
        r["ev_up"] = np.log(d.ev_high.shift(-1) / c)
        r["ev_dn"] = np.log(c / d.ev_low.shift(-1))
        r["ev_close"] = np.log(d.ev_close.shift(-1) / c)
        out.append(r)
    return pd.concat(out)


def boot_ci(x, n=2000, q=(5, 95)):
    if len(x) < 3:
        return np.nan, np.nan
    m = RNG.choice(x, size=(n, len(x)), replace=True).mean(axis=1)
    return tuple(np.percentile(m, q))


def event_study(f, fw):
    rows = []
    for name, spec in SIGNALS.items():
        ev = events(f, name)
        state = f[spec.get("state", name)]
        for sym, g in fw.groupby("symbol"):
            g = g[g.index.isin(state.dropna().index)]  # baseline: days where the signal's inputs exist
            g = g.assign(period=period_of(g.index))
            e = g[g.index.isin(ev)]
            for per in ("dev", "oot", "all"):
                gb = g if per == "all" else g[g.period == per]
                eb = e if per == "all" else e[e.period == per]
                for k in HORIZONS:
                    x = eb[f"ret{k}"].dropna().to_numpy()
                    base = gb[f"ret{k}"].dropna()
                    lo, hi = boot_ci(x - base.mean())
                    rows.append(dict(signal=name, symbol=sym, period=per, horizon=k, n=len(x),
                                     mean=x.mean() if len(x) else np.nan, median=np.median(x) if len(x) else np.nan,
                                     pct_up=(x > 0).mean() if len(x) else np.nan,
                                     base_mean=base.mean(), base_pct_up=(base > 0).mean(),
                                     excess=x.mean() - base.mean() if len(x) else np.nan, excess_ci5=lo, excess_ci95=hi,
                                     mae_median=eb[f"mae{k}"].median(), base_mae_median=gb[f"mae{k}"].median(),
                                     mfe_median=eb[f"mfe{k}"].median(), base_mfe_median=gb[f"mfe{k}"].median()))
    return pd.DataFrame(rows)


QUINTILE_FEATURES = ["VIX", "VIX/VIX3M", "VIX9D/VIX", "VIX3M/VIX6M", "SDEX/VIX", "SDEX/VOLI", "TDEX/SDEX", "VXN/VIX",
                     "VOLI_IVP", "VIX_z30", "S5FD", "NDFD", "stress_count"]


def quintiles(f, fw):
    rows = []
    for feat in QUINTILE_FEATURES:
        x = f[feat].dropna()
        dev = x[x.index <= DEV_END]
        if feat == "stress_count":
            bucket = x.astype(int)
        else:
            edges = np.unique(np.percentile(dev, [20, 40, 60, 80]))
            bucket = pd.Series(np.searchsorted(edges, x, side="right") + 1, index=x.index)
        for sym, g in fw.groupby("symbol"):
            g = g.join(bucket.rename("q"), how="inner").join(x.rename("value"))
            g["period"] = period_of(g.index)
            for (per, q), b in g.groupby(["period", "q"]):
                rows.append(dict(feature=feat, symbol=sym, period=per, bucket=q, n=len(b),
                                 value_min=b.value.min(), value_max=b.value.max(),
                                 ret5=b.ret5.mean(), up5=(b.ret5 > 0).mean(), ret20=b.ret20.mean(),
                                 up20=(b.ret20 > 0).mean(), mae20=b.mae20.median(), rv5=b.rv5.mean(),
                                 next_range=b.next_range.mean(), next_absret=b.next_absret.mean()))
    return pd.DataFrame(rows)


def implied_vs_actual(f, fw):
    """How well does each vol index predict the next day's move? sigma = index / sqrt(252) (one trading day)."""
    rows = []
    for src in ("VIX", "VOLI", "VXN"):
        sig = (f[src] / 100 / np.sqrt(252)).rename("sig")
        for sym, g in fw.groupby("symbol"):
            g = g.join(sig, how="inner").dropna(subset=["sig", "next_absret"])
            g["period"] = period_of(g.index)
            for per, b in list(g.groupby("period")) + [("all", g)]:
                z = b.next_ret / b.sig
                rows.append(dict(vol_source=src, symbol=sym, period=per, n=len(b),
                                 pct_beyond_1sd=(z.abs() > 1).mean(), pct_beyond_2sd=(z.abs() > 2).mean(),
                                 realized_over_implied=(b.next_ret.std() / b.sig.mean()),
                                 range_over_sigma_median=(b.next_range / b.sig).median(),
                                 corr_sigma_vs_absret=np.corrcoef(b.sig, b.next_absret)[0, 1],
                                 corr_sigma_vs_range=np.corrcoef(b.sig, b.next_range)[0, 1]))
    return pd.DataFrame(rows)


def expected_volatility_zones(f, fw):
    """Hit rates of the Pine 'Expected Volatility' zones (anchor = prior close, a = V/16, b = V/sqrt(365))."""
    rows = []
    for src in ("VOLI", "VIX", "VXN"):
        v = (f[src] / 100).rename("v")
        for sym, g in fw.groupby("symbol"):
            g = g.join(v, how="inner").dropna(subset=["v", "ev_up", "ev_dn"])
            g["period"] = period_of(g.index)
            for per, b in list(g.groupby("period")) + [("all", g)]:
                for unit, div in (("b=V/sqrt365", np.sqrt(365)), ("a=V/16", 16.0)):
                    s = b.v / div
                    for k in (0.25, 0.5, 1.0, 1.5):
                        rows.append(dict(vol_source=src, symbol=sym, period=per, unit=unit, k=k, n=len(b),
                                         hit_up=(b.ev_up >= k * s).mean(), hit_dn=(b.ev_dn >= k * s).mean(),
                                         hit_either=((b.ev_up >= k * s) | (b.ev_dn >= k * s)).mean(),
                                         hit_both=((b.ev_up >= k * s) & (b.ev_dn >= k * s)).mean(),
                                         close_inside=(b.ev_close.abs() <= k * s).mean()))
    return pd.DataFrame(rows)


def regime_moves(f, fw):
    """Next-day move relative to VIX-implied sigma, split by each chart state (does the state add information
    beyond the level of VIX itself?)."""
    sig = (f["VIX"] / 100 / np.sqrt(252)).rename("sig")
    states = ["term_inverted", "near_stress", "skew_stress", "skew_capitulation", "tail_crowded", "tech_stress",
              "iv_high", "breadth_thrust", "breadth_washout"]
    rows = []
    for sym, g in fw.groupby("symbol"):
        g = g.join(sig, how="inner").join(f[states])
        g["period"] = period_of(g.index)
        for st in states:
            for per, b in list(g.groupby("period")) + [("all", g)]:
                b = b.dropna(subset=[st, "next_range", "sig"])
                for val, bb in b.groupby(b[st].astype(bool)):
                    rows.append(dict(state=st, value=val, symbol=sym, period=per, n=len(bb),
                                     next_range_pct=bb.next_range.mean(), range_over_sigma=(bb.next_range / bb.sig).mean(),
                                     absret_over_sigma=(bb.next_absret / bb.sig).mean(),
                                     rth_gap_abs=bb.next_rth_gap.abs().mean()))
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f = load_features()
    fut = pd.read_parquet(STUDY / "vol_signals" / "daily_futures.parquet")
    fw = forward_table(fut)
    fw = fw[fw.index.isin(f.index)]
    for name, fn in (("events", event_study), ("quintiles", quintiles), ("implied_vs_actual", implied_vs_actual),
                     ("ev_zones", expected_volatility_zones), ("regime_moves", regime_moves)):
        df = fn(f, fw)
        df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.5f")
        print(f"wrote results/{name}.csv ({len(df)} rows)")


if __name__ == "__main__":
    main()
