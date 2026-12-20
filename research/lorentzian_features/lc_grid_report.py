"""Summarise results/optimiser/grid_<tf>.parquet: what an optimiser would pick on Select, and what it did on Confirm."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
D = HERE / "results" / "optimiser"
USD = 20.0
DEFAULT = dict(features="RSI14+RSI9+WT10_11+CCI20+ADX20", k=8, vol_filter=True, regime="-0.1", adx_filter="off",
               ema200=False, kernel="rate", exit="strict", stop_tp="none")
DIMS = ["n_feats", "k", "vol_filter", "regime", "adx_filter", "ema200", "kernel", "exit", "stop_tp"]


def load(tf):
    d = pd.read_parquet(D / f"grid_{tf}.parquet")
    for s in ("sel", "conf"):
        d[f"{s}_usd"] = d[f"{s}_net"] * USD
        d[f"{s}_gross_usd"] = d[f"{s}_gross"] * USD
        d[f"{s}_pf"] = d[f"{s}_win"] / d[f"{s}_loss"].replace(0, np.nan)
        d[f"{s}_per_trade"] = d[f"{s}_usd"] / d[f"{s}_n"].replace(0, np.nan)
    return d


def fmt(r):
    return (f"Select {int(r.sel_n)} trades ${r.sel_usd:+,.0f} PF {r.sel_pf:.2f} | "
            f"Confirm {int(r.conf_n)} trades ${r.conf_usd:+,.0f} PF {r.conf_pf:.2f}")


def report(tf, out):
    d = load(tf)
    d = d[(d.sel_n >= 100) & (d.conf_n >= 30)].copy()
    p = lambda *a: print(*a, file=out)
    p(f"\n## {tf}: {len(d):,} settings with at least 100 Select trades and 30 Confirm trades\n")
    dm = np.ones(len(d), bool)
    for k, v in DEFAULT.items():
        dm &= (d[k] == v).to_numpy()
    if dm.any():
        p("Default settings:", fmt(d[dm].iloc[0]), "\n")
    p(f"- Positive on Select after costs: {(d.sel_usd > 0).mean():.1%}; on Confirm: {(d.conf_usd > 0).mean():.1%}; "
      f"on both: {((d.sel_usd > 0) & (d.conf_usd > 0)).mean():.1%}")
    p(f"- Rank correlation of $ per trade, Select vs Confirm: {d.sel_per_trade.corr(d.conf_per_trade, method='spearman'):+.2f}")
    p(f"- Same, before costs: {(d.sel_gross_usd / d.sel_n).corr(d.conf_gross_usd / d.conf_n, method='spearman'):+.2f}\n")
    top = d.sort_values("sel_usd", ascending=False)
    p("What the optimiser picks (best on Select) and what happened next:\n")
    p("| Rank on Select | Settings | Select net | Select PF | Confirm net | Confirm PF |")
    p("|---|---|---|---|---|---|")
    for i, (_, r) in enumerate(top.head(10).iterrows(), 1):
        s = (f"{r.features}, k={r.k}, vol={'on' if r.vol_filter else 'off'}, regime={r.regime}, adx={r.adx_filter}, "
             f"ema200={'on' if r.ema200 else 'off'}, kernel={r.kernel}, exit={r.exit}, stop/tp={r.stop_tp}")
        p(f"| {i} | {s} | ${r.sel_usd:+,.0f} ({int(r.sel_n)}) | {r.sel_pf:.2f} | ${r.conf_usd:+,.0f} ({int(r.conf_n)}) | {r.conf_pf:.2f} |")
    p("")
    for q, name in ((10, "top 10"), (100, "top 100"), (int(len(d) * 0.01), "top 1%")):
        t = top.head(q)
        p(f"- {name} on Select: average Select ${t.sel_usd.mean():+,.0f}, average Confirm ${t.conf_usd.mean():+,.0f}, "
          f"{(t.conf_usd > 0).mean():.0%} positive on Confirm")
    pf = d[d.sel_n >= 300].sort_values("sel_pf", ascending=False)
    if len(pf):
        r = pf.iloc[0]
        p(f"- Best profit factor on Select (300+ trades): {r.features}, k={r.k}, {r.kernel}, {r.exit}, {r.stop_tp}: {fmt(r)}")
    p("\nDoes any single setting help on both periods? (median $ per trade across all settings with that value)\n")
    p("| Setting | Value | Select $/trade | Confirm $/trade |")
    p("|---|---|---|---|")
    for dim in DIMS:
        g = d.groupby(dim)[["sel_per_trade", "conf_per_trade"]].median()
        for v, r in g.iterrows():
            p(f"| {dim} | {v} | {r.sel_per_trade:+.1f} | {r.conf_per_trade:+.1f} |")
    feats = sorted({f for s in d.features for f in s.split("+")})
    p("\n| Feature included | Select $/trade | Confirm $/trade |")
    p("|---|---|---|")
    for f in feats:
        m = d.features.str.split("+").apply(lambda x: f in x)
        p(f"| {f} | {d[m].sel_per_trade.median():+.1f} | {d[m].conf_per_trade.median():+.1f} |")
    return top


if __name__ == "__main__":
    tfs = sys.argv[1:] or ["1h", "15min", "5min"]
    with open(D / "report.md", "w") as out:
        print("# Optimiser grid: picked on Select (2020-2023), checked on Confirm (2024-01 to 2025-07)\n", file=out)
        print("Net = after $15 per round trip (commission + 1 tick slippage each side), 1 NQ contract.", file=out)
        for tf in tfs:
            if (D / f"grid_{tf}.parquet").exists():
                report(tf, out)
    print((D / "report.md").read_text())
