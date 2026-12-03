"""
Does implied volatility (VIX, VXN, VIX/VIX3M) improve the session size forecast? NQ (ES with --symbol es).

    python3 research/stats/session_size_vol.py [--symbol es]

Base     the full model from session_size_forecast.py: log range ~ log usual + log ATR % + log ratio of the last four
         sessions (+ gap % and Monday for Asia). Fitted on dev (2010-06 -> 2022) only.
Added    one block at a time, each value taken at the last official close BEFORE the session's trading day
         (Asia starts the evening before, so even NY PM uses the prior day's close - nothing from the same day):
           + log VIX                 30-day S&P 500 implied vol
           + log VXN                 30-day Nasdaq-100 implied vol (the natural one for NQ)
           + log VIX/VIX3M           term structure: >1 = inverted (stress), <0.9 = calm
           + log VXN + log VIX/VIX3M
           + log VXN + log VIX/VIX3M + 1-day change in log VXN   (a fresh shock that ATR has not caught yet)
         Because ATR is in the model, log VXN works as implied vs realised: a positive coefficient means
         "options expect more movement than recent sessions showed, and they are right".
Scores   R2 of log range, median absolute error in % of the forecast, 80% band coverage (dev residual quantiles of that
         model), on holdout (2023 -> 2025-07-09) and OOT (2025-07-10 -> 2026-11-24).
         NOTE: the OOT window was already looked at once (session_oot_check.py), so it is no longer untouched;
         holdout is the main test, OOT a second look.
Also     dev coefficient with a 95% block bootstrap (blocks of 20 sessions); the holdout gain split by VIX/VIX3M
         regime and by whether VXN jumped (top fifth of 1-day changes) - where implied vol should help most.
Output   research/output/session_size_vol{_sym}.txt and .json
"""
import json
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
import research.stats.session_size_forecast as SF

OUT = ROOT / "research" / "output"
VOL = ROOT / "Vix and Volatility study" / "data" / "vol_indexes"
NAMES = SF.NAMES
pd.set_option("display.width", 230)


def prior_close(sym, dates):
    v = pd.read_csv(VOL / f"{sym}.csv", parse_dates=["date"]).set_index("date").close.dropna().sort_index()
    i = v.index.searchsorted(pd.DatetimeIndex(dates), side="left") - 1            # last close strictly before
    out = np.where(i >= 0, v.to_numpy()[np.clip(i, 0, None)], np.nan)
    prev = np.where(i >= 1, v.to_numpy()[np.clip(i - 1, 0, None)], np.nan)
    return out, prev


def scores(y, yhat, q):
    e = y - yhat
    return {"R2": 1 - (e ** 2).sum() / ((y - y.mean()) ** 2).sum(), "MAE %": np.median(np.abs(np.exp(e) - 1)) * 100,
            "in 80%": ((e >= q[10]) & (e <= q[90])).mean() * 100, "n": len(y)}


def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("--symbol", default="nq"); sym = ap.parse_known_args()[0].symbol
    SF.SYM = sym
    d = SF.build()
    vix, _ = prior_close("VIX", d.sess); vxn, vxn_p = prior_close("VXN", d.sess); v3, _ = prior_close("VIX3M", d.sess)
    d["log VIX"] = np.log(vix); d["log VXN"] = np.log(vxn); d["log VIX/VIX3M"] = np.log(vix / v3)
    d["VXN 1-day change (log)"] = np.log(vxn / vxn_p)
    d["regime"] = np.select([vix / v3 < 0.9, vix / v3 < 1.0], ["calm (<0.9)", "normal (0.9-1)"], "inverted (>=1)")
    VARS = {"base (current model)": [], "+ VIX": ["log VIX"], "+ VXN": ["log VXN"], "+ VIX/VIX3M": ["log VIX/VIX3M"],
            "+ VXN + VIX/VIX3M": ["log VXN", "log VIX/VIX3M"],
            "+ VXN + VIX/VIX3M + VXN change": ["log VXN", "log VIX/VIX3M", "VXN 1-day change (log)"]}
    txt, page, summ = [__doc__], {"targets": {}}, []
    for target in NAMES:
        g = d[d.name == target].copy()
        need = ["usual", "atr_pct", "gap_pct"] + [f"r{k}" for k in range(1, SF.LAGS + 1)]
        keep = (g[need].notna().all(1) & g[[f"ok{k}" for k in range(1, SF.LAGS + 1)]].fillna(False).all(1)
                & (g[need[3:]] > 0).all(1) & g[["log VIX", "log VXN", "log VIX/VIX3M", "VXN 1-day change (log)"]].notna().all(1))
        g = g.loc[keep]
        X0, y = SF.design(g, target), np.log(g.rng_pct)
        per = g.period.to_numpy()
        dv = per == "dev"
        jump_cut = np.percentile(g.loc[dv, "VXN 1-day change (log)"], 80)
        res, preds = {}, {}
        txt.append("\n" + "=" * 120 + f"\n{target}  dev n={dv.sum()}, holdout n={(per == 'holdout').sum()}, OOT n={(per == 'oot').sum()}")
        crow = []
        for lab, extra in VARS.items():
            X = pd.concat([X0, g[extra]], axis=1)
            b = SF.fit(X[dv], y[dv]); yh = X @ b
            q = {p: np.percentile((y - yh)[dv], p) for p in (10, 90)}
            res[lab] = {p_: scores(y[per == p_], yh[per == p_], q) for p_ in ("dev", "holdout", "oot")}
            preds[lab] = yh
            if extra:
                rng = np.random.default_rng(5); Xd, yd = X[dv], y[dv]; blk = np.arange(len(Xd)) // 20; nb = blk.max() + 1
                bs = []
                for _ in range(300):
                    idx = np.concatenate([np.where(blk == j)[0] for j in rng.integers(0, nb, nb)])
                    bs.append(SF.fit(Xd.iloc[idx], yd.iloc[idx])[extra].to_numpy())
                lo, hi = np.percentile(np.array(bs), [2.5, 97.5], 0)
                for k, e in enumerate(extra):
                    crow.append({"model": lab, "input": e, "coef": b[e], "lo": lo[k], "hi": hi[k],
                                 "ATR coef in this model": b["log ATR %"]})
        t = pd.DataFrame({(lab, p_): r[p_] for lab, r in res.items() for p_ in ("dev", "holdout", "oot")}).T
        txt.append("\nScores (R2 of log range; MAE = median miss in % of the forecast; in 80% should be about 80):\n"
                   + t.round(3).to_string())
        txt.append("\nAdded inputs, dev coefficient and 95% block-bootstrap range (log-log: 0.3 on log VXN = VXN 10% higher "
                   "-> forecast about 3% bigger):\n" + pd.DataFrame(crow).round(3).to_string(index=False))
        # where it should help: by regime and VXN jumps (holdout + OOT together, and each)
        best = "+ VXN + VIX/VIX3M"
        sp = []
        for p_ in ("holdout", "oot"):
            m = per == p_
            grp = {"all": m, **{f"regime {r}": m & (g.regime.to_numpy() == r) for r in ["calm (<0.9)", "normal (0.9-1)", "inverted (>=1)"]},
                   "VXN jumped (top fifth)": m & (g["VXN 1-day change (log)"].to_numpy() > jump_cut)}
            for k, mm in grp.items():
                if mm.sum() < 10:
                    continue
                e0 = np.abs(np.exp(y[mm] - preds["base (current model)"][mm]) - 1); e1 = np.abs(np.exp(y[mm] - preds[best][mm]) - 1)
                bias0 = np.median(y[mm] - preds["base (current model)"][mm]); bias1 = np.median(y[mm] - preds[best][mm])
                sp.append({"period": p_, "group": k, "n": int(mm.sum()), "MAE base %": 100 * np.median(e0), f"MAE {best} %": 100 * np.median(e1),
                           "bias base %": 100 * (np.exp(bias0) - 1), "bias new %": 100 * (np.exp(bias1) - 1)})
        txt.append(f"\nWhere it helps: base vs '{best}' by VIX/VIX3M regime and VXN jumps (bias = median actual vs forecast, "
                   "+ = sessions bigger than forecast):\n" + pd.DataFrame(sp).round(1).to_string(index=False))
        page["targets"][target] = {"scores": {lab: r for lab, r in res.items()}, "coef": crow, "split": sp}
        for lab, r in res.items():
            summ.append({"session": target, "model": lab, "R2 dev": r["dev"]["R2"], "R2 hold": r["holdout"]["R2"], "R2 OOT": r["oot"]["R2"],
                         "MAE hold %": r["holdout"]["MAE %"], "MAE OOT %": r["oot"]["MAE %"],
                         "80% hold": r["holdout"]["in 80%"], "80% OOT": r["oot"]["in 80%"]})
    s = pd.DataFrame(summ)
    txt.insert(1, "\nSUMMARY\n" + s.round(3).to_string(index=False))
    page["summary"] = s.round(4).to_dict("records")
    sfx = "" if sym == "nq" else "_" + sym
    (OUT / f"session_size_vol{sfx}.txt").write_text("\n".join(txt) + "\n", encoding="utf-8")
    (OUT / f"session_size_vol{sfx}.json").write_text(json.dumps(page, default=float), encoding="utf-8")
    print("\n".join(txt[1:]))


if __name__ == "__main__":
    main()
