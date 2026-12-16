"""Phase 5 - the frozen systems on Dev, OOT and the lockbox (PLAN §16).
    python3 research/blueprint/system/run_phase5.py dev       # Dev column of the pass table + deflated Sharpe
    python3 research/blueprint/system/run_phase5.py oot       # once
    python3 research/blueprint/system/run_phase5.py lockbox   # once, after OOT
Reads results/frozen.json (must carry frozen_commit for oot / lockbox). Writes results/phase5_<split>.txt and
cache/phase5_<split>_trades.parquet. Needs cache/days_<split>.parquet (bias/build_cache.py <split>)."""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from system import core as K                         # noqa: E402
from system.run_phase4 import fit_model, prep        # noqa: E402

pd.set_option("display.width", 250)
CACHE, RES = HERE / "cache", HERE / "results"
N_TRIALS = 460


def deflated_sharpe(net, n_trials, sr_var):
    """Bailey & Lopez de Prado: P(true per-trade Sharpe > the best expected from n_trials of noise)."""
    sr = net.mean() / net.std(ddof=1)
    g3 = pd.Series(net).skew()
    g4 = pd.Series(net).kurt() + 3
    em = 0.5772156649
    sr0 = np.sqrt(sr_var) * ((1 - em) * norm.ppf(1 - 1 / n_trials) + em * norm.ppf(1 - 1 / (n_trials * np.e)))
    z = (sr - sr0) * np.sqrt(len(net) - 1) / np.sqrt(1 - g3 * sr + (g4 - 1) / 4 * sr ** 2)
    return float(norm.cdf(z)), float(sr), float(sr0)


def trial_sr_var():
    """Variance of per-trade Sharpe across the cells tested in phases 2b and 3 (phase 2 cells: same idea, mostly
    negative; left out because its table keeps no per-cell t for the filtered rows)."""
    a = pd.read_csv(RES / "phase2b_cells.csv")
    b = pd.read_csv(RES / "phase3_grid.csv")
    a, b = a[a.n >= 100], b[b.n >= 100]      # small cells' Sharpe estimates are mostly sampling noise (n = 5 -> sd 0.45)
    sr = pd.concat([a.t_net / np.sqrt(a.n), b.t_net / np.sqrt(b.n)]).replace([np.inf, -np.inf], np.nan).dropna()
    return float(sr.var())


def max_null_t(n_trials):
    """Expected best t-stat among n_trials independent no-edge tests (the simple multiple-testing bar)."""
    em = 0.5772156649
    return float((1 - em) * norm.ppf(1 - 1 / n_trials) + em * norm.ppf(1 - 1 / (n_trials * np.e)))


def meta_filter(c, frozen, ctx_dev_trades):
    """Final C1 meta model: fitted once on all Dev trades (only used if phase 4 kept the filter)."""
    m = frozen["meta_C1"]
    feats = m["features"]
    tr = ctx_dev_trades
    med = tr[feats].median()
    sc, model = fit_model(prep(tr, feats, med), (tr.net > 0).astype(int).to_numpy())
    thr = np.quantile(model.predict_proba(sc.transform(prep(tr, feats, med)))[:, 1], 1 / 3)
    p = model.predict_proba(sc.transform(prep(c, feats, med)))[:, 1]
    return c[p >= thr]


def checks(split, s, s_vs=None):
    pf, net, ted = s.get("pf", np.nan), s.get("net", np.nan), s.get("t_edge", np.nan)
    if split == "dev":
        return {"net > 0, t >= 2": net > 0 and s.get("t_net", 0) >= 2, "PF >= 1.15": pf >= 1.15,
                "beats control (t >= 2)": s.get("edge", 0) > 0 and ted >= 2,
                "years + >= 4/6": int(s["yrs_pos"].split("/")[0]) >= 4, ">= 4 trades/month": s["per_mo"] >= 4}
    if split == "oot":
        return {"net > 0": net > 0, "PF >= 1.05": pf >= 1.05, "beats control": s.get("edge", 0) > 0}
    yp, yn = (int(x) for x in s_vs["yrs_pos"].split("/"))
    return {"net > 0 (vol-scaled costs)": s_vs["net"] > 0, "PF >= 1.05 (vol-scaled)": s_vs["pf"] >= 1.05,
            "beats control": s.get("edge", 0) > 0, "years + >= 5/8 (vol-scaled)": yp >= 5}


def fmt(s):
    return ", ".join(f"{k} {v:.2f}" if isinstance(v, (float, np.floating)) else f"{k} {v}" for k, v in s.items())


def main(split):
    t0 = time.time()
    frozen = json.loads((RES / "frozen.json").read_text())
    if split != "dev" and not frozen.get("frozen_commit"):
        raise SystemExit("freeze first: frozen.json has no frozen_commit")
    nib, dev_atr = frozen["narrow_ib_atr"], frozen["dev_median_atr"]
    days = pd.read_parquet(CACHE / f"days_{split}.parquet")
    ctx = K.context(split)
    dev_c1 = None
    if frozen.get("meta_C1", {}).get("keep"):
        cd = pd.read_parquet(CACHE / "phase3_cands_dev.parquet")
        cd = cd[cd.cand == "C1"]
        ctx_dev = ctx if split == "dev" else K.context("dev")
        ex = frozen["exits"]["C1"]
        dev_c1 = K.run_variant(ctx_dev, cd, ex["stop"], ex["target"], ex["hold"], control=False)
    txt = [f"PHASE 5 - FROZEN SYSTEMS ON {split.upper()} (PLAN §16). frozen_commit {frozen.get('frozen_commit', '-')}",
           f"narrow IB < {nib:.4f} ATR; costs $6.50 RT + 1 tick per market fill; 5 MNQ ($10 / NQ pt).", ""]
    all_tr = []
    for name in K.CANDS:
        ex = frozen["exits"][name]
        c = K.add_day_features(K.candidates(ctx, name, nib, split), days)
        if name == "C1" and dev_c1 is not None:
            c = meta_filter(c, frozen, dev_c1)
        tr = K.run_variant(ctx, c, ex["stop"], ex["target"], ex["hold"])
        tr["cand"] = name
        tr["net_vs"] = K.vol_scaled(tr, dev_atr)
        all_tr.append(tr)
        s = K.stats(tr)
        txt += [f"{name} {K.CANDS[name]}  exit {ex['stop']} / {ex['target']} / {ex['hold']} min"
                f"{'  + meta filter' if name == 'C1' and dev_c1 is not None else ''}",
                f"  actual costs: {fmt(s)}"]
        s_vs = None
        if split == "lockbox":
            s_vs = K.stats(tr.assign(net=tr.net_vs, ctrl=tr.ctrl + tr.net_vs - tr.net))   # control gets the same cost scaling
            txt.append(f"  vol-scaled:   {fmt(s_vs)}")
        if split == "dev":
            ho = tr[tr.sess > K.FIT_END]
            s_ho = K.stats(ho)
            txt.append(f"  hold-out 2023-07-10 -> 2025-07-09: {fmt(s_ho)}")
            dsr, sr, sr0 = deflated_sharpe(tr.net.to_numpy(), N_TRIALS, trial_sr_var())
            txt.append(f"  deflated Sharpe (full Dev, {N_TRIALS} trials, trial variance from cells with n >= 100): "
                       f"P = {dsr:.3f} (per-trade SR {sr:.3f} vs noise max {sr0:.3f}); pass needs > 0.95")
            txt.append(f"  simple bar: best t among {N_TRIALS} no-edge tests is about {max_null_t(N_TRIALS):.2f}; "
                       f"full-Dev t_net {s['t_net']:.2f}, t_edge {s.get('t_edge', np.nan):.2f}")
            ck = checks("dev", s_ho)
            ck["years + >= 4/6"] = int(s["yrs_pos"].split("/")[0]) >= 4          # §9: full Dev years, not the hold-out
            ck["deflated Sharpe > 0.95"] = dsr > 0.95
        else:
            ck = checks(split, s, s_vs)
        yr = tr.groupby(tr.sess.dt.year).agg(n=("net", "size"), net=("net", "mean"), tot=("net", "sum"),
                                             **({"net_vs": ("net_vs", "mean")} if split == "lockbox" else {}))
        txt += ["  checks: " + "; ".join(f"{k}: {'PASS' if v else 'fail'}" for k, v in ck.items()),
                f"  => {'PASSES' if all(ck.values()) else 'FAILS'} the {split} column", "  by year:",
                "    " + yr.round(2).to_string().replace("\n", "\n    "),
                "  exits: " + tr.why.value_counts().to_string().replace("\n", ", "), ""]
    T = pd.concat(all_tr, ignore_index=True)
    T.to_parquet(CACHE / f"phase5_{split}_trades.parquet", index=False)
    comb = T.sort_values("i_fill")
    txt += ["Descriptive only (not a pre-registered system): C1 and C2 together, " + fmt(K.stats(comb)), ""]
    if split == "lockbox":
        txt.append("Descriptive only: C1 + C2 vol-scaled, " + fmt(K.stats(comb.assign(net=comb.net_vs, ctrl=comb.ctrl + comb.net_vs - comb.net))))
    (RES / f"phase5_{split}.txt").write_text("\n".join(txt))
    print("\n".join(txt))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
