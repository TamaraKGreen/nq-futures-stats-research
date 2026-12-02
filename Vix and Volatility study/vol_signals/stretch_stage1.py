"""Stage 1: more ways to measure whether VIX is stretched, against the spring / z-score benchmarks.

    python "Vix and Volatility study/vol_signals/stretch_stage1.py"

Every measure on day t uses data up to t only (rolling or expanding fits, filtered not smoothed), except
`hp2_*`, the standard two-sided HP filter, which is included ONLY to show how much look-ahead flatters it.
dev = through 2022, oot = 2023 on. Cut-offs for the "top 5%" tests are fitted on dev.

Measures (x = log VIX):
  z30          benchmark: 30-day z-score of VIX
  spring       benchmark: log(VIX / VIX3M)
  pct252       plain percentile rank of VIX over the past year
  cond_pct     conditional percentile: residual of x on log VIX3M (rolling 3y OLS), ranked against the past year
  pc_slope     curve PCA (log VIX9D, VIX, VIX3M, VIX6M; rolling 2y): slope factor, standardised (front above back > 0)
  pc_curv      curve PCA: curvature factor, standardised
  mahal        Mahalanobis distance of the curve shape (VIX9D/VIX, VIX/VIX3M, VIX3M/VIX6M logs; rolling 2y), signed by slope
  har_resid    HAR: x_t minus its forecast from x_{t-1}, 5d and 22d averages (rolling 3y fit), in residual sd
  har_pred20   HAR direct 20-day forecast of the change in x (fit on pairs completed by t); expected path back
  hmm_pspike   3-state Gaussian HMM on (x, 5d change in x), refit every year on all earlier data, filtered prob of the
               highest-VIX state
  hmm_disp     x minus the probability-weighted state mean, in state sd
  vrp          log(VIX / 20d realised S&P volatility)
  hp1_21/63/126 one-sided HP cycle (Kalman local linear trend), cut-off periods 21 / 63 / 126 days
  hamilton     Hamilton filter: x_t minus its forecast from x_{t-21..t-24} (rolling 3y OLS), in residual sd
  hp2_63       two-sided HP cycle, 63-day cut-off (LOOK-AHEAD, reference only)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STUDY = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(STUDY))
from vol_signals.signals import load_closes  # noqa: E402
from vol_signals.study import boot_ci, period_of, DEV_END  # noqa: E402
from vol_signals.spring import outcome_table, spearmanr, H  # noqa: E402

OUT = STUDY / "vol_signals" / "results"
VOL = STUDY / "data" / "vol_indexes"


def pct_rank(s, n=252):
    return s.rolling(n + 1).apply(lambda a: (a[:-1] < a[-1]).mean(), raw=True)


def rolling_ols_resid(y, X, w):
    """Residual of y_t from an OLS fit on the last w rows (inclusive of t), and the residual sd."""
    y = y.to_numpy(float)
    X = np.column_stack([np.ones(len(y))] + [c.to_numpy(float) for c in X])
    res = np.full(len(y), np.nan)
    sd = np.full(len(y), np.nan)
    for t in range(w, len(y)):
        Y, Z = y[t - w + 1:t + 1], X[t - w + 1:t + 1]
        ok = ~np.isnan(Y) & ~np.isnan(Z).any(axis=1)
        if ok.sum() < w * 0.8 or np.isnan(y[t]) or np.isnan(X[t]).any():
            continue
        b, *_ = np.linalg.lstsq(Z[ok], Y[ok], rcond=None)
        e = Y[ok] - Z[ok] @ b
        res[t] = y[t] - X[t] @ b
        sd[t] = e.std()
    return res, sd


def rolling_ols_predict(y, X, w, lag):
    """Predict y for row t using a fit on rows whose target was known by t (rows <= t - lag)."""
    yv = y.to_numpy(float)
    Xv = np.column_stack([np.ones(len(yv))] + [c.to_numpy(float) for c in X])
    pred = np.full(len(yv), np.nan)
    for t in range(w + lag, len(yv)):
        lo, hi = t - lag - w + 1, t - lag + 1
        Y, Z = yv[lo:hi], Xv[lo:hi]
        ok = ~np.isnan(Y) & ~np.isnan(Z).any(axis=1)
        if ok.sum() < w * 0.8 or np.isnan(Xv[t]).any():
            continue
        b, *_ = np.linalg.lstsq(Z[ok], Y[ok], rcond=None)
        pred[t] = Xv[t] @ b
    return pred


def curve_pca(c, w=504):
    L = np.log(c[["VIX9D", "VIX", "VIX3M", "VIX6M"]])
    S = pd.DataFrame({"a": np.log(c.VIX9D / c.VIX), "b": np.log(c.VIX / c.VIX3M), "c": np.log(c.VIX3M / c.VIX6M)})
    slope = np.full(len(L), np.nan)
    curv = np.full(len(L), np.nan)
    mahal = np.full(len(L), np.nan)
    Lv, Sv = L.to_numpy(), S.to_numpy()
    for t in range(w, len(L)):
        win = Lv[t - w + 1:t + 1]
        if np.isnan(win).any():
            continue
        mu = win.mean(axis=0)
        cov = np.cov(win.T)
        vals, vecs = np.linalg.eigh(cov)
        order = np.argsort(vals)[::-1]
        vals, vecs = vals[order], vecs[:, order]
        v1 = vecs[:, 1] * (1 if vecs[0, 1] > vecs[3, 1] else -1)  # slope: front loading > back
        v2 = vecs[:, 2] * (1 if (vecs[1, 2] + vecs[2, 2]) < (vecs[0, 2] + vecs[3, 2]) else -1)  # curvature: ends > middle
        d = Lv[t] - mu
        slope[t] = d @ v1 / np.sqrt(vals[1])
        curv[t] = d @ v2 / np.sqrt(vals[2])
        sw = Sv[t - w + 1:t + 1]
        smu, scov = sw.mean(axis=0), np.cov(sw.T)
        ds = Sv[t] - smu
        mahal[t] = np.sqrt(ds @ np.linalg.solve(scov, ds)) * np.sign(Sv[t, 1] - smu[1])
    return slope, curv, mahal


# ---------------- HMM (diagonal Gaussian, scaled forward-backward, EM) ----------------
def _logpdf(X, mu, var):
    return -0.5 * (np.log(2 * np.pi * var).sum(axis=1)[None, :] + (((X[:, None, :] - mu[None]) ** 2) / var[None]).sum(axis=2))


def hmm_fit(X, k=3, iters=60, seed=0):
    rng = np.random.default_rng(seed)
    T, d = X.shape
    q = np.quantile(X[:, 0], np.linspace(0.15, 0.85, k))
    mu = np.column_stack([q] + [np.full(k, X[:, j].mean()) for j in range(1, d)])
    var = np.tile(X.var(axis=0), (k, 1))
    A = np.full((k, k), 0.02 / (k - 1))
    np.fill_diagonal(A, 0.98)
    pi = np.full(k, 1 / k)
    for _ in range(iters):
        B = np.exp(_logpdf(X, mu, var) - _logpdf(X, mu, var).max(axis=1, keepdims=True))
        alpha = np.zeros((T, k))
        cs = np.zeros(T)
        a = pi * B[0]
        cs[0] = a.sum()
        alpha[0] = a / cs[0]
        for t in range(1, T):
            a = (alpha[t - 1] @ A) * B[t]
            cs[t] = a.sum()
            alpha[t] = a / cs[t]
        beta = np.ones((T, k))
        for t in range(T - 2, -1, -1):
            beta[t] = (A @ (B[t + 1] * beta[t + 1])) / cs[t + 1]
        g = alpha * beta
        g /= g.sum(axis=1, keepdims=True)
        xi = np.zeros((k, k))
        for t in range(T - 1):
            m = alpha[t][:, None] * A * (B[t + 1] * beta[t + 1])[None, :]
            xi += m / m.sum()
        A = xi / xi.sum(axis=1, keepdims=True)
        pi = g[0]
        w = g.sum(axis=0)
        mu = (g.T @ X) / w[:, None]
        var = np.maximum((g.T @ (X ** 2)) / w[:, None] - mu ** 2, 1e-6)
        _ = rng
    order = np.argsort(mu[:, 0])
    return pi[order], A[np.ix_(order, order)], mu[order], var[order]


def hmm_filter(X, pi, A, mu, var):
    T, k = len(X), len(pi)
    lp = _logpdf(X, mu, var)
    B = np.exp(lp - lp.max(axis=1, keepdims=True))
    out = np.zeros((T, k))
    a = pi * B[0]
    out[0] = a / a.sum()
    for t in range(1, T):
        a = (out[t - 1] @ A) * B[t]
        out[t] = a / a.sum()
    return out


def hmm_walkforward(x):
    feat = pd.DataFrame({"x": x, "d5": x - x.shift(5)}).dropna()
    years = sorted(set(feat.index.year))
    p_spike = pd.Series(np.nan, index=feat.index)
    disp = pd.Series(np.nan, index=feat.index)
    for y in years:
        if y < 2000:
            continue
        train = feat[feat.index.year < y].to_numpy()
        pi, A, mu, var = hmm_fit(train)
        upto = feat[feat.index.year <= y]
        post = hmm_filter(upto.to_numpy(), pi, A, mu, var)  # filtered: uses only data up to each day
        yr = upto.index.year == y
        p_spike[upto.index[yr]] = post[yr, -1]
        m = post[yr] @ mu[:, 0]
        s = np.sqrt(post[yr] @ var[:, 0])
        disp[upto.index[yr]] = (upto.x.to_numpy()[yr] - m) / s
        print(f"  HMM {y}: state means (log VIX) {np.round(mu[:, 0], 2)}")
    return p_spike, disp


# ---------------- HP filters ----------------
def hp_lambda(period):
    return 1 / (4 * (1 - np.cos(2 * np.pi / period)) ** 2)


def hp_one_sided(x, lam):
    """Kalman filter for the local linear trend model whose smoother is the HP filter (filtered = one-sided)."""
    F = np.array([[1.0, 1.0], [0.0, 1.0]])
    Q = np.array([[0.0, 0.0], [0.0, 1.0 / lam]])
    Hm = np.array([1.0, 0.0])
    s, P = None, None
    out = np.full(len(x), np.nan)
    for t, v in enumerate(x):
        if np.isnan(v):
            continue
        if s is None:
            s, P = np.array([v, 0.0]), np.eye(2) * 1.0
            continue
        s = F @ s
        P = F @ P @ F.T + Q
        S = Hm @ P @ Hm + 1.0
        K = P @ Hm / S
        s = s + K * (v - Hm @ s)
        P = P - np.outer(K, Hm) @ P
        out[t] = v - s[0]
    return out


def hp_two_sided(x, lam):
    n = len(x)
    D = np.zeros((n - 2, n))
    for i in range(n - 2):
        D[i, i:i + 3] = [1, -2, 1]
    trend = np.linalg.solve(np.eye(n) + lam * D.T @ D, x)
    return x - trend


def features():
    c = load_closes()
    spx = pd.read_csv(VOL / "SPX.csv", parse_dates=["date"], index_col="date")["close"].reindex(c.index)
    f = pd.DataFrame(index=c.index)
    x = np.log(c.VIX)
    f["VIX"] = c.VIX
    f["z30"] = (c.VIX - c.VIX.rolling(30).mean()) / c.VIX.rolling(30).std()
    f["spring"] = np.log(c.VIX / c.VIX3M)
    f["pct252"] = pct_rank(c.VIX)
    print("conditional percentile ...")
    res, _ = rolling_ols_resid(x, [np.log(c.VIX3M)], 756)
    f["cond_pct"] = pct_rank(pd.Series(res, index=c.index))
    print("curve PCA / Mahalanobis ...")
    f["pc_slope"], f["pc_curv"], f["mahal"] = curve_pca(c)
    print("HAR ...")
    xl = x.shift(1)
    w5 = x.shift(1).rolling(5).mean()
    m22 = x.shift(1).rolling(22).mean()
    res, sd = rolling_ols_resid(x, [xl, w5, m22], 756)
    f["har_resid"] = res / sd
    w5n, m22n = x.rolling(5).mean(), x.rolling(22).mean()
    f["har_pred20"] = rolling_ols_predict(x.shift(-20) - x, [x, w5n, m22n], 756, 20)
    print("HMM (walk-forward, yearly refit) ...")
    f["hmm_pspike"], f["hmm_disp"] = hmm_walkforward(x)
    rv = np.log(spx).diff().rolling(20).std() * np.sqrt(252) * 100
    f["vrp"] = np.log(c.VIX / rv)
    for p in (21, 63, 126):
        f[f"hp1_{p}"] = hp_one_sided(x.to_numpy(), hp_lambda(p))
    res, sd = rolling_ols_resid(x, [x.shift(21), x.shift(22), x.shift(23), x.shift(24)], 756)
    f["hamilton"] = res / sd
    xs = x[x.index >= "2009-01-01"]
    f["hp2_63"] = pd.Series(hp_two_sided(xs.to_numpy(), hp_lambda(63)), index=xs.index)
    for k in H:
        f[f"vix_chg{k}"] = x.shift(-k) - x
    return f


MEAS = ["z30", "spring", "pct252", "cond_pct", "pc_slope", "pc_curv", "mahal", "har_resid", "har_pred20",
        "hmm_pspike", "hmm_disp", "vrp", "hp1_21", "hp1_63", "hp1_126", "hamilton", "hp2_63"]


def evaluate(f, fw):
    rows = []
    common = f.index >= pd.Timestamp("2011-06-01")  # every measure available (VIX9D from 2011, 2y PCA window)
    for m in MEAS:
        cut = f.loc[(f.index <= DEV_END) & common, m].dropna().quantile(0.95)
        for per in ("dev", "oot"):
            ff = f[(period_of(f.index) == per) & common]
            r = dict(measure=m, period=per)
            for k in H:
                a = ff[[m, f"vix_chg{k}"]].dropna()
                r[f"rho_vix{k}"] = spearmanr(a[m], a[f"vix_chg{k}"]).statistic
            top = ff[ff[m] >= cut]
            r["top_n_days"] = int(top[m].notna().sum())
            r["top_vix20"] = top["vix_chg20"].mean()
            r["top_vix20_down"] = (top["vix_chg20"] < 0).mean()
            for sym, g in fw.groupby("symbol"):
                g = g[g.index.isin(ff.index)].join(ff[[m]], how="inner")
                a = g[[m, "ret20"]].dropna()
                r[f"rho_ret20_{sym}"] = spearmanr(a[m], a["ret20"]).statistic
                a = g[[m, "rng_fwd5"]].dropna()
                r[f"rho_rng5_{sym}"] = spearmanr(a[m], a["rng_fwd5"]).statistic
                x = g.loc[g[m] >= cut, "ret20"].dropna()
                b = g["ret20"].dropna().mean()
                r[f"top_ex20_{sym}"] = x.mean() - b
                lo, hi = boot_ci((x - b).to_numpy())
                r[f"top_ex20_{sym}_ci"] = f"[{lo:+.3f}, {hi:+.3f}]"
            rows.append(r)
    return pd.DataFrame(rows)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    f = features()
    fw = outcome_table()
    fw = fw[fw.index.isin(f.index)]
    res = evaluate(f, fw)
    res.to_csv(OUT / "stretch_stage1.csv", index=False, float_format="%.4f")
    f[MEAS + [f"vix_chg{k}" for k in H]].to_csv(OUT / "stretch_stage1_features.csv", float_format="%.5f")
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    print(res.round(3).to_string())


if __name__ == "__main__":
    main()
