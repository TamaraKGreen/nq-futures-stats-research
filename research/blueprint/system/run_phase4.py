"""Phase 4 - meta-label filter for C1 on Dev (PLAN §15).   python3 research/blueprint/system/run_phase4.py
Needs phase 3 (results/frozen.json, cache/phase3_cands_dev.parquet). Writes results/phase4_meta.txt and adds the
decision to results/frozen.json."""
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from system import core as K   # noqa: E402

pd.set_option("display.width", 250)
CACHE, RES = HERE / "cache", HERE / "results"
TEST_YEARS = [2022, 2023, 2024, 2025]
FEATS = ["f_mins", "f_orb_w", "f_stop", "f_wait", "f_gap", "f_on", "f_vwap_rth", "f_vwap_day", "f_move5"]
EMBARGO = 5


def fit_model(X, y):
    sc = StandardScaler().fit(X)
    m = LogisticRegression(C=1.0, max_iter=1000).fit(sc.transform(X), y)
    return sc, m


def prep(df, feats, med):
    return df[feats].fillna(med).to_numpy(float)


def main():
    t0 = time.time()
    frozen = json.loads((RES / "frozen.json").read_text())
    ex = frozen["exits"]["C1"]
    feats = FEATS if ex["stop"] == "struct" else [f for f in FEATS if f != "f_stop"]
    cands = pd.read_parquet(CACHE / "phase3_cands_dev.parquet")
    c = cands[cands.cand == "C1"].reset_index(drop=True)
    ctx = K.context("dev")
    tr = K.run_variant(ctx, c, ex["stop"], ex["target"], ex["hold"])
    tr["y"] = (tr.net > 0).astype(int)
    sess_list = np.array(sorted(pd.to_datetime(ctx.d.sess.unique())))

    rows, filt_all, unf_all, coefs = [], [], [], []
    for yr in TEST_YEARS:
        start = pd.Timestamp(f"{yr}-01-01")
        k = np.searchsorted(sess_list, np.datetime64(start))
        cut = sess_list[max(k - EMBARGO, 0)]
        train = tr[tr.sess < cut]
        med = train[feats].median()
        sc, m = fit_model(prep(train, feats, med), train.y.to_numpy())
        thr = float(np.quantile(m.predict_proba(sc.transform(prep(train, feats, med)))[:, 1], 1 / 3))
        coefs.append(pd.Series(m.coef_[0], index=feats, name=yr))
        test_c = c[c.sess.dt.year == yr].copy()
        test_c["p"] = m.predict_proba(sc.transform(prep(test_c, feats, med)))[:, 1]
        keep = test_c[test_c.p >= thr]
        f_tr = K.run_variant(ctx, keep, ex["stop"], ex["target"], ex["hold"])
        u_tr = tr[tr.sess.dt.year == yr]
        filt_all.append(f_tr)
        unf_all.append(u_tr)
        rows.append(dict(year=yr, train_n=len(train), thr=thr, unf_n=len(u_tr), unf_net=u_tr.net.mean(),
                         unf_tot=u_tr.net.sum(), filt_n=len(f_tr), filt_net=f_tr.net.mean(), filt_tot=f_tr.net.sum()))
    res = pd.DataFrame(rows)
    F, U = pd.concat(filt_all), pd.concat(unf_all)
    sF, sU = K.stats(F), K.stats(U)
    months = (U.sess.max() - U.sess.min()).days / 30.44
    keep_filter = bool(sF["net"] > sU["net"] and sF["tot"] > sU["tot"] and len(F) / months >= 4)
    frozen["meta_C1"] = dict(keep=keep_filter, features=feats, rule="skip if P < 33rd pct of training predictions",
                             oof_unfiltered=dict(n=len(U), net=sU["net"], tot=sU["tot"]),
                             oof_filtered=dict(n=len(F), net=sF["net"], tot=sF["tot"], per_mo=len(F) / months))
    frozen["meta_C2"] = dict(keep=False, why="too few Dev trades to fit a classifier (PLAN §15)")
    (RES / "frozen.json").write_text(json.dumps(frozen, indent=2, default=float))

    def fmt(s):
        return {k: (round(v, 2) if isinstance(v, (float, np.floating)) else v) for k, v in s.items()}
    txt = ["PHASE 4 - META-LABEL FILTER, C1 (PLAN §15). Logistic, walk-forward by year, 5-session embargo.",
           f"Exit (frozen in phase 3): {ex['stop']} / {ex['target']} / {ex['hold']} min. Features: {feats}", "",
           res.round(3).to_string(index=False), "",
           "Out-of-fold 2022-2025 H1 together:", f"  unfiltered {fmt(sU)}", f"  filtered   {fmt(sF)}", "",
           f"Keep filter: {keep_filter}  (needs filtered > unfiltered on net/trade AND total, and >= 4 trades/month)", "",
           "Standardised coefficients by test year (+ = more likely to win):",
           pd.concat(coefs, axis=1).round(3).to_string()]
    (RES / "phase4_meta.txt").write_text("\n".join(txt))
    print("\n".join(txt))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
