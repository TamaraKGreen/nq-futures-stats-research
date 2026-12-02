"""Stage 2: does combining the stretch measures (gradient-boosted trees) beat the best single measure?

    python "Vix and Volatility study/vol_signals/stretch_stage2.py"     (run stretch_stage1.py first)

Walk-forward: for each test year 2015-2026 the models are trained on all earlier days, with a 20-trading-day gap
before the test year so no training target overlaps it. Predictions are therefore all out-of-sample.
Targets: change in log VIX over 20 days, NQ / ES 20-day return, NQ / ES average daily range over the next 5 days.
Models compared on the same out-of-sample days:
  spring_lin  linear fit on log(VIX/VIX3M) alone (the stage-1 winner)
  z30_lin     linear fit on the 30-day z-score alone (the usual approach)
  ridge_all   linear (ridge) fit on all features: does combining help without non-linearity?
  gbm_all     LightGBM on all features: does non-linearity / interaction help?
Score: rank correlation of prediction with outcome, 2015-2022 and 2023-2026, and the mean outcome in the top /
bottom 10% of predictions. SHAP (mean |contribution|) on a model trained to the end of 2022 ranks the features.
"""
import sys
import warnings
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
import shap
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore")
STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY))
from vol_signals.signals import load_closes  # noqa: E402
from vol_signals.spring import outcome_table  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
FEATS = ["spring", "hmm_pspike", "mahal", "hamilton", "pct252", "har_pred20", "z30", "cond_pct", "vrp", "hp1_126",
         "pc_slope", "pc_curv", "log_vix", "eq_shift", "spring_vel3", "near", "tech"]
GAP = 20


def build():
    f = pd.read_csv(OUT / "stretch_stage1_features.csv", parse_dates=[0], index_col=0)
    c = load_closes().reindex(f.index)
    f["log_vix"] = np.log(c.VIX)
    x3 = np.log(c.VIX3M)
    f["eq_shift"] = x3 - x3.rolling(252).median()
    f["spring_vel3"] = f.spring - f.spring.shift(3)
    f["near"] = np.log(c.VIX9D / c.VIX)
    f["tech"] = np.log(c.VXN / c.VIX)
    fw = outcome_table()
    for sym in ("nq", "es"):
        g = fw[fw.symbol == sym]
        f[f"ret20_{sym}"] = g["ret20"].reindex(f.index)
        f[f"rng5_{sym}"] = g["rng_fwd5"].reindex(f.index)
    f = f[f.index >= "2011-06-01"]
    return f


def fit_predict(model, Xtr, ytr, Xte):
    if model == "gbm_all":
        m = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=7, min_child_samples=60,
                              subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, verbose=-1)
        m.fit(Xtr, ytr)
        return m.predict(Xte)
    sc = StandardScaler().fit(Xtr)
    m = Ridge(alpha=10.0 if model == "ridge_all" else 1e-6).fit(sc.transform(Xtr), ytr)
    return m.predict(sc.transform(Xte))


COLS = {"spring_lin": ["spring"], "z30_lin": ["z30"], "ridge_all": FEATS, "gbm_all": FEATS}


def walk_forward(f, target):
    preds = {k: pd.Series(np.nan, index=f.index) for k in COLS}
    for y in range(2015, 2027):
        test = f.index.year == y
        if not test.any():
            continue
        start = f.index[test][0]
        cut = f.index[f.index < start]
        if len(cut) <= GAP:
            continue
        train_end = cut[-GAP - 1]
        tr = f[(f.index <= train_end)].dropna(subset=FEATS + [target])
        te = f[test].dropna(subset=FEATS)
        for k, cols in COLS.items():
            preds[k][te.index] = fit_predict(k, tr[cols].to_numpy(), tr[target].to_numpy(), te[cols].to_numpy())
    return pd.DataFrame(preds)


def score(p, y):
    rows = []
    for per, mask in (("2015-2022", p.index.year <= 2022), ("2023-2026", p.index.year >= 2023)):
        for k in p.columns:
            a = pd.DataFrame({"p": p.loc[mask, k], "y": y[mask]}).dropna()
            if len(a) < 50:
                continue
            rho = a.p.rank().corr(a.y.rank())
            hi = a[a.p >= a.p.quantile(0.9)].y.mean()
            lo = a[a.p <= a.p.quantile(0.1)].y.mean()
            # block bootstrap (60-day blocks) for the rank correlation
            r = []
            rng = np.random.default_rng(1)
            n = len(a)
            for _ in range(300):
                starts = rng.integers(0, n - 60, size=n // 60 + 1)
                idx = np.concatenate([np.arange(s, s + 60) for s in starts])[:n]
                b = a.iloc[idx]
                r.append(b.p.rank().corr(b.y.rank()))
            rows.append(dict(period=per, model=k, n=len(a), rho=rho, rho_ci5=np.percentile(r, 5), rho_ci95=np.percentile(r, 95),
                             top10_mean=hi, bottom10_mean=lo, all_mean=a.y.mean()))
    return rows


def shap_rank(f, target):
    tr = f[f.index <= "2022-11-30"].dropna(subset=FEATS + [target])
    m = lgb.LGBMRegressor(n_estimators=300, learning_rate=0.03, num_leaves=7, min_child_samples=60,
                          subsample=0.8, subsample_freq=1, colsample_bytree=0.8, reg_lambda=5.0, verbose=-1)
    m.fit(tr[FEATS], tr[target])
    sv = shap.TreeExplainer(m).shap_values(tr[FEATS])
    imp = pd.Series(np.abs(sv).mean(axis=0), index=FEATS)
    return (imp / imp.sum()).sort_values(ascending=False)


def main():
    f = build()
    targets = {"vix_chg20": "VIX change 20d", "ret20_nq": "NQ return 20d", "ret20_es": "ES return 20d",
               "rng5_nq": "NQ avg range next 5d", "rng5_es": "ES avg range next 5d"}
    rows, imps = [], {}
    for t, name in targets.items():
        print(f"walk-forward: {name}")
        p = walk_forward(f, t)
        for r in score(p, f[t]):
            r["target"] = name
            rows.append(r)
        imps[name] = shap_rank(f, t)
    res = pd.DataFrame(rows)[["target", "period", "model", "n", "rho", "rho_ci5", "rho_ci95", "top10_mean", "bottom10_mean", "all_mean"]]
    res.to_csv(OUT / "stretch_stage2.csv", index=False, float_format="%.4f")
    imp = pd.DataFrame(imps)
    imp.to_csv(OUT / "stretch_stage2_shap.csv", float_format="%.4f")
    pd.set_option("display.width", 250)
    print(res.round(3).to_string())
    print(imp.round(3).to_string())


if __name__ == "__main__":
    main()
